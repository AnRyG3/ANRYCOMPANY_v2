import json,re
from pathlib import Path
u=Path("F:/ANRYCAMPANY/reel_assets/mri_series/mri_magnetic_denture_reservation_20261213_samples")
p=u/"video/video_manifest.json"
m=json.loads(p.read_text(encoding="utf-8"))
log=(u/"video/audio_measurements.txt").read_text(encoding="utf-8")
pauses=[float(x) for x in re.findall(r"silence_duration: ([0-9.]+)",log)]
m["verification"]["auditory_review"]="unavailable: audio tool results not perceivable in this environment"
m["verification"]["video_visual_review"]="sampled across entire video including closing CTA"
m["verification"]["reading_query_review"]=True
m["verification"]["max_internal_silence_seconds"]=max(pauses[:-1])
p.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding="utf-8")
print("duration",m["duration_seconds"],"max_internal_silence",max(pauses[:-1]),"video_bytes",Path(m["video"]).stat().st_size)

