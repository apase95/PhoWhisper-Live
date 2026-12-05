import {valid} from '../protocol/validate';
import type {Segment} from './transcript';
type Message = Segment | {type: 'ready' | 'completed', session_id: string} | {type: 'error', code: string};
export function connect(onMessage: (msg: Message) => void, onEnd: (code: string) => void) {
  const ws = new WebSocket(process.env.NEXT_PUBLIC_LIVE_WS ?? 'ws://127.0.0.1:8765/ws/live');
  let state = 'await_ready';
  let session = '';
  let closed = false;
  const end = (reason: string) => { if (!closed) { closed = true; ws.close(); onEnd(reason); } };
  const timeout = setTimeout(() => end('timeout'), 8000);
  ws.onopen = () => ws.send(JSON.stringify({v:1,type:'start',audio_format:{encoding:'pcm_s16le',sample_rate:16000,channels:1}}));
  ws.onmessage = ({data}) => {
    let msg: Message;
    try { msg = JSON.parse(data); } catch { end('bad_message'); return; }
    // A partial already in transit when Stop was sent is harmless and ignored.
    if (state === 'draining' && valid('streaming','server',msg) && msg.type === 'partial') return;
    if (state === 'streaming' && valid('draining','server',msg) && msg.type === 'completed') state = 'draining'; // server idle/age drain
    if (!valid(state,'server',msg)) { end('bad_message'); return; }
    if (msg.type === 'error') { end(msg.code); return; }
    if (msg.type === 'ready') { clearTimeout(timeout); state = 'streaming'; session = msg.session_id; }
    if (msg.type === 'completed') {
      if (msg.session_id !== session) { end('bad_message'); return; }
      clearTimeout(timeout); closed = true; ws.close();
    }
    onMessage(msg);
  };
  ws.onerror = () => end('network');
  ws.onclose = () => { clearTimeout(timeout); end('disconnected'); };
  return {
    pcm(buffer: ArrayBuffer) {
      if (closed || state !== 'streaming') return;
      if (ws.bufferedAmount + buffer.byteLength > 64000) { end('overloaded'); return; }
      ws.send(buffer);
    },
    stop() { if (!closed && state === 'streaming') { state = 'draining'; ws.send(JSON.stringify({v:1,type:'stop'})); } },
    close() { clearTimeout(timeout); closed = true; ws.close(); },
  };
}
