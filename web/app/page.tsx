'use client';
import {useEffect, useRef, useState} from 'react';
import {openRecorder} from '../recorder';
import {connect} from '../socket';
import {type Segment, update} from '../transcript';

export default function Page() {
  const [state, setState] = useState('Sẵn sàng');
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
      setRecording(false); setState('Đang chốt');
      timer = setTimeout(() => finish('Lỗi: hết thời gian chốt'), 13000);
      void recorder.stop().then(() => { if (alive) socket?.stop(); });
    }};
    setSegments([]); setBusy(true); setState('Đang xin quyền micro');
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (!alive) { stream.getTracks().forEach(t => t.stop()); return; }
      setState('Đang kết nối');
      socket = connect(async msg => {
        if (!alive) return;
        if (msg.type === 'ready') {
          try {
            const opened = await openRecorder(stream!, data => socket?.pcm(data));
            if (!alive) { opened.close(); return; }
            recorder = opened; setRecording(true); setState('Đang thu');
          } catch { finish('Lỗi: không thể mở bộ thu'); }
        } else if (msg.type === 'completed') finish('Đã hoàn tất');
        else if (msg.type === 'partial' || msg.type === 'final') setSegments(old => update(old,msg));
      }, reason => finish(`Phiên bị ngắt (${reason})`));
    } catch { finish('Không thể truy cập micro. Kiểm tra quyền trình duyệt.'); }
  }
  return <main><h1>PhoWhisper Live</h1><p role="status">{state}</p>
    <button disabled={busy} onClick={start}>Bắt đầu</button>{' '}
    <button disabled={!recording} onClick={() => current.current?.stop()}>Dừng</button>
    <section aria-label="Bản chép">{segments.map(s => <p key={s.segment_id} data-kind={s.type}>{s.text}{s.type === 'partial' && <em>{busy ? ' (nháp)' : ' (chưa chốt)'}</em>}</p>)}</section>
  </main>;
}
