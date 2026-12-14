"""Segmentatore candidato e loss binaria calcolata sui soli pixel validi."""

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
    """Decoder U-Net con connessioni MobileNetV3-Small e output [B,2,H,W].

    Con weights=None la prova sintetica non richiede download. La scelta dei
    pesi preaddestrati e della configurazione finale resta prevista al giorno 3.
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
            # Bloccare i parametri non basta: BatchNorm aggiornerebbe le proprie statistiche.
            self.encoder.eval()
        return self

    def forward(self, image):
        # Conserviamo le caratteristiche a più scale per le connessioni del decoder.
        original_size = image.shape[-2:]
        skips = []
        x = image
        for index, block in enumerate(self.encoder):
            x = block(x)
            if index in self.skip_indices:
                skips.append(x)
        x = self.bottleneck(skips[-1])
        
        # Ogni risalita riallinea la geometria e unisce le caratteristiche dell'encoder.
        for block, skip in zip(self.decoder, reversed(skips[:-1])):
            x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            x = block(torch.cat((x, skip), dim=1))
        return F.interpolate(
            self.classifier(x), size=original_size, mode="bilinear", align_corners=False
        )


def segmentation_loss(logits, target, valid, *, dice_weight=1.0, smooth=1e-6):
    """CE media e soft Dice dei rifiuti aggregate sui pixel validi del batch.

    target: long [B,H,W] con valori 0/1; valid: bool [B,H,W]. Un batch interamente
    ignorato genera ValueError e dovrà essere saltato senza aggiornare i pesi.
    I target senza rifiuti restano validi e penalizzano le probabilità positive.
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
    
    # Selezioniamo prima dell'aggregazione: i pixel ignorati non contribuiscono a loss e gradienti.
    selected_logits = logits.permute(0, 2, 3, 1)[valid]
    selected_target = target[valid]
    ce = F.cross_entropy(selected_logits, selected_target)
    probability = selected_logits.softmax(dim=1)[:, 1]
    foreground = selected_target.to(probability.dtype)
    dice = 1 - (2 * (probability * foreground).sum() + smooth) / (
        probability.sum() + foreground.sum() + smooth
    )
    return {"total": ce + dice_weight * dice, "ce": ce, "dice": dice}
