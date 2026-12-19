"""実MRI横断像を画面5のモニター表示領域だけに合成する。"""
from pathlib import Path
import gzip
import hashlib
import json
import struct

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'reel_assets/mri_longform_youtube_samples'
SOURCE = ASSETS / 'scene06_cut05_source'
volume_path = SOURCE / 'sub-000103_acq-standard_T1w.nii.gz'
raw = gzip.decompress(volume_path.read_bytes())
dimensions = struct.unpack_from('<8h', raw, 40)[1:4]
assert struct.unpack_from('<h', raw, 70)[0] == 4
offset = int(struct.unpack_from('<f', raw, 108)[0])
volume = np.frombuffer(raw, dtype='<i2', offset=offset).reshape(dimensions, order='F')
slope, intercept = struct.unpack_from('<2f', raw, 112)
if slope != 0:
    volume = volume.astype('float32') * slope + intercept
# sformの軸方向はほぼRAS。元撮像の横断面を放射線学的表示で配置する。
indices = [210, 190, 170, 150]
window_max = float(np.percentile(volume[volume > 0], 99.5))
panel = Image.new('RGB', (720, 480), (10, 11, 13))
for position, index in enumerate(indices):
    pixels = volume[:, :, index].T[::-1, ::-1]
    pixels = np.clip(pixels / window_max * 255, 0, 255).astype('uint8')
    image = Image.fromarray(pixels).convert('RGB')
    image.thumbnail((330, 224), Image.Resampling.LANCZOS)
    column, row = position % 2, position // 2
    panel.paste(image, (column * 360 + (360 - image.width) // 2,
                        row * 240 + (240 - image.height) // 2))
draw = ImageDraw.Draw(panel)
draw.line((360, 0, 360, 479), fill=(70, 74, 80))
draw.line((0, 240, 719, 240), fill=(70, 74, 80))
panel.save(SOURCE / '同一症例_横断像4分割.png')

original = Image.open(ASSETS / 'scene06_cut05_candidate_v1.png').convert('RGB')
# モニター内部の画像表示領域のみ。筐体と既存ツールバーを含めない。
corners = [(253, 225), (928, 251), (934, 667), (261, 684)]
target = [(0, 0), (719, 0), (719, 479), (0, 479)]
equations, values = [], []
for (x, y), (u, v) in zip(corners, target):
    equations.extend(([x, y, 1, 0, 0, 0, -u*x, -u*y],
                      [0, 0, 0, x, y, 1, -v*x, -v*y]))
    values.extend((u, v))
coefficients = np.linalg.solve(equations, values)
warped = panel.transform(original.size, Image.Transform.PERSPECTIVE,
                         coefficients, Image.Resampling.BICUBIC)
mask = Image.new('L', original.size, 0)
ImageDraw.Draw(mask).polygon(corners, fill=255)
result = Image.composite(warped, original, mask)
outside = np.asarray(mask) == 0
assert np.array_equal(np.asarray(original)[outside], np.asarray(result)[outside])
output = ASSETS / 'scene06_cut05_candidate_v2.png'
result.save(output)
record = {
    'source_sha256': hashlib.sha256(volume_path.read_bytes()).hexdigest(),
    'shape': dimensions, 'slice_indices_zero_based': indices,
    'display': '元撮像の横断面、上方を前方、左右反転で放射線学的表示',
    'window': [0, window_max], 'monitor_polygon': corners,
    'unchanged_outside_monitor': True,
}
(SOURCE / '加工記録.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(output)
