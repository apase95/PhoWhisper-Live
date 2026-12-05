'use client';
import {useEffect, useRef, useState} from 'react';
import {openRecorder} from '../recorder';
import {connect} from '../socket';
import {type Segment, segmentTime, update} from '../transcript';

export default function Page() {
  const [state, setState] = useState('Ready');
  const [segments, setSegments] = useState<Segment[]>([]);
  const [recording,setRecording] = useState(false);
  const [busy,setBusy] = useState(false);
  const current = useRef<null | {cancel: () => void, stop: () => void}>(null);
  useEffect(() => {
    const clean = () => current.current?.cancel();
    window.addEventListener('pagehide', clean);
    return () => { window.removeEventListener('pagehide', clean); clean(); };
  }, []);
  async function start() {
    if (current.current) return;
    let stream: MediaStream | undefined;
    let recorder: Awaited<ReturnType<typeof openRecorder>> | undefined;
    let socket: ReturnType<typeof connect> | undefined;
    let alive = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    function cancel() {
      if (!alive) return;
      alive = false; clearTimeout(timer); recorder?.close(); socket?.close(); stream?.getTracks().forEach(t => t.stop()); current.current = null;
    }
    function finish(message: string) { if (alive) { cancel(); setBusy(false); setRecording(false); setState(message); } }
    current.current = {cancel, stop: () => {
      if (!recorder || !socket) return;
      setRecording(false); setState('Finishing transcript…');
      timer = setTimeout(() => finish('Timed out while finishing the transcript.'), 13000);
      void recorder.stop().then(() => { if (alive) socket?.stop(); });
    }};
    setSegments([]); setBusy(true); setState('Requesting microphone access…');
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (!alive) { stream.getTracks().forEach(t => t.stop()); return; }
      setState('Connecting…');
      socket = connect(async msg => {
        if (!alive) return;
        if (msg.type === 'ready') {
          try {
            const opened = await openRecorder(stream!, data => socket?.pcm(data));
            if (!alive) { opened.close(); return; }
            recorder = opened; setRecording(true); setState('Recording');
          } catch { finish('Could not start recording.'); }
        } else if (msg.type === 'completed') finish('Completed');
        else if (msg.type === 'partial' || msg.type === 'final') setSegments(old => update(old,msg));
      }, reason => finish(`Session interrupted (${reason})`));
    } catch { finish('Cannot access the microphone. Check your browser permissions.'); }
  }
  const showWarning = !busy && state !== 'Ready' && state !== 'Completed';
  return (
    <main className="mx-auto grid w-full max-w-[1536px] gap-5 px-4 py-5 sm:px-8 sm:py-9 lg:px-[5.55%] lg:py-14">
      <section aria-labelledby="live-title" data-recording={recording}
        className="live-panel live-frame relative isolate flex min-h-[380px] flex-col items-center justify-center overflow-hidden rounded-3xl border border-line px-5 py-7 text-center sm:min-h-[460px] lg:min-h-[530px]">
        <h1 id="live-title" className="absolute top-5 left-5 text-xs font-semibold tracking-[.18em] text-muted uppercase sm:top-7 sm:left-8">PhoWhisper Live</h1>
        <div aria-hidden="true" className="relative mt-7 grid size-[198px] place-items-center rounded-full border border-lilac/10 sm:mt-0 sm:size-[280px] lg:size-[318px]">
          <div className="absolute inset-[8%] rounded-full border border-lilac/15" />
          <div className="live-robot grid h-[85px] w-[110px] place-items-center rounded-[28px] border border-lilac/80 sm:h-[116px] sm:w-[150px] sm:rounded-[40px]">
            <div className="flex h-[63%] w-[75%] items-center justify-center gap-[30%] rounded-[19px] bg-[#150b23] sm:rounded-[24px]">
              <span className="live-eye h-6 w-2.5 rounded-full sm:h-8 sm:w-3.5" />
              <span className="live-eye h-6 w-2.5 rounded-full sm:h-8 sm:w-3.5" />
            </div>
          </div>
        </div>
        <div aria-hidden="true" className="live-wave mt-1 flex h-7 items-center gap-[4px] text-lilac" style={{opacity: recording ? 1 : .45}}>
          {[5, 12, 19, 11, 24, 17, 8, 19, 13, 8, 15, 9, 5].map((height, i) =>
            <span key={i} className="w-[3px] rounded-full bg-current" style={{height, animationDelay: `${i * -75}ms`}} />)}
        </div>
        <p role="status" className={`mt-2 text-lg font-medium sm:text-2xl ${showWarning ? 'text-rose-200' : ''}`}>{state}</p>
        <div className="mt-6 flex w-full max-w-[460px] flex-wrap justify-center gap-3 sm:mt-8">
          <button type="button" disabled={busy} onClick={start}
            className="min-h-12 min-w-28 flex-1 rounded-xl border border-lilac bg-lilac/10 px-4 py-2.5 font-medium shadow-[0_0_0_3px_#b474eb2b] transition hover:bg-lilac/25 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-lilac disabled:opacity-45">Start</button>
          <button type="button" disabled={!recording} onClick={() => current.current?.stop()}
            className="min-h-12 min-w-28 flex-1 rounded-xl border border-rose-300/80 bg-rose-400/10 px-4 py-2.5 font-medium text-rose-100 transition hover:bg-rose-400/25 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-rose-300 disabled:opacity-45">Stop</button>
        </div>
      </section>
      <section aria-labelledby="transcript-title" className="live-panel min-h-[220px] rounded-3xl border border-line p-5 sm:p-8 lg:px-14">
        <h2 id="transcript-title" className="text-2xl font-semibold tracking-wide sm:text-3xl">Transcript</h2>
        {segments.length === 0 ? (
          <p className="mt-5 text-muted">{busy ? 'Waiting for speech…' : 'Start recording to see your transcript here.'}</p>
        ) : (
          <ol className="mt-5 grid gap-4">
            {segments.map(s => (
              <li key={s.segment_id} data-kind={s.type} className="grid grid-cols-[3.3rem_minmax(0,1fr)] items-baseline gap-3 break-words text-base sm:grid-cols-[6rem_minmax(0,1fr)] sm:text-xl">
                <span className="font-medium tabular-nums text-lilac">{segmentTime(s.start_sample)}</span>
                <span><span lang="vi" translate="no">{s.text}</span>{s.type === 'partial' && <span className="ml-2 text-xs font-semibold text-lilac">{busy ? 'Draft' : 'Unfinished'}</span>}</span>
              </li>
            ))}
          </ol>
        )}
      </section>
    </main>
  );
}
