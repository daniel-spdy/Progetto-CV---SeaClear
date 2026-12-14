"""Candidate segmenter and masked binary segmentation loss."""

import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import mobilenet_v3_small


class ConvBlock(nn.Sequential):
    def __init__(self, in_channels, out_channels):
        super().__init__(
            nn.Conv2d(in_channels, out_channels, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1),
            nn.ReLU(inplace=True),
        )


class MobileNetUNet(nn.Module):
    """U-Net decoder with MobileNetV3-Small skips; outputs [B,2,H,W].

    weights=None makes this synthetic check offline. Pretrained weights and
    the final experiment configuration remain a separate day-3 decision.
    """

    skip_indices = (0, 1, 3, 8, 12)

    def __init__(self, *, weights=None, freeze_encoder=True):
        super().__init__()
        self.encoder = mobilenet_v3_small(weights=weights).features
        self.freeze_encoder = freeze_encoder
        channels = [self.encoder[i].out_channels for i in self.skip_indices]
        self.bottleneck = ConvBlock(channels[-1], 128)
        self.decoder = nn.ModuleList()
        previous = 128
        for skip_channels, output_channels in zip(reversed(channels[:-1]), (96, 64, 32, 16)):
            self.decoder.append(ConvBlock(previous + skip_channels, output_channels))
            previous = output_channels
        self.classifier = nn.Conv2d(previous, 2, 1)
        if freeze_encoder:
            self.encoder.requires_grad_(False)
            self.encoder.eval()

    def train(self, mode=True):
        super().train(mode)
        if self.freeze_encoder:
            # Frozen parameters alone would still allow BatchNorm updates.
            self.encoder.eval()
        return self

    def forward(self, image):
        original_size = image.shape[-2:]
        skips = []
        x = image
        for index, block in enumerate(self.encoder):
            x = block(x)
            if index in self.skip_indices:
                skips.append(x)
        x = self.bottleneck(skips[-1])
        for block, skip in zip(self.decoder, reversed(skips[:-1])):
            x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            x = block(torch.cat((x, skip), dim=1))
        return F.interpolate(
            self.classifier(x), size=original_size, mode="bilinear", align_corners=False
        )


def segmentation_loss(logits, target, valid, *, dice_weight=1.0, smooth=1e-6):
    """Mean CE + foreground soft Dice, aggregated over valid batch pixels.

    target: long [B,H,W], values 0/1. valid: bool [B,H,W]. A fully ignored
    batch raises ValueError; the future trainer must skip it without an update.
    Empty foreground remains valid: false positive probabilities are penalized.
    """
    if logits.ndim != 4 or logits.shape[1] != 2:
        raise ValueError("Expected logits [B,2,H,W].")
    if target.shape != (logits.shape[0], *logits.shape[2:]) or valid.shape != target.shape:
        raise ValueError("Logits, target and validity must have aligned shapes.")
    if target.dtype != torch.long or valid.dtype != torch.bool:
        raise ValueError("Expected long target and boolean validity.")
    if not torch.all((target == 0) | (target == 1)):
        raise ValueError("Target values must be 0/1, including ignored pixels.")
    if not valid.any():
        raise ValueError("Batch has no valid pixels; skip it without an optimizer update.")
    if smooth <= 0 or dice_weight < 0:
        raise ValueError("Expected positive smooth and nonnegative Dice weight.")
    # Select before reducing: ignored pixels contribute to neither loss nor gradient.
    selected_logits = logits.permute(0, 2, 3, 1)[valid]
    selected_target = target[valid]
    ce = F.cross_entropy(selected_logits, selected_target)
    probability = selected_logits.softmax(dim=1)[:, 1]
    foreground = selected_target.to(probability.dtype)
    dice = 1 - (2 * (probability * foreground).sum() + smooth) / (
        probability.sum() + foreground.sum() + smooth
    )
    return {"total": ce + dice_weight * dice, "ce": ce, "dice": dice}
