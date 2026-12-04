export type Segment = {type: 'partial' | 'final', segment_id: number, revision: number, start_sample: number, text: string};
export function update(segments: Segment[], event: Segment) {
  const old = segments.find(s => s.segment_id === event.segment_id);
  if (old && (old.type === 'final' || old.revision >= event.revision)) return segments;
  return [...segments.filter(s => s.segment_id !== event.segment_id), event].sort((a,b) => a.segment_id - b.segment_id);
}

export function segmentTime(sample: number) {
  const seconds = Math.floor(sample / 16000);
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}
