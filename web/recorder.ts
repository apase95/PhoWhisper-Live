export async function openRecorder(stream: MediaStream, onPCM: (buffer: ArrayBuffer) => void) {
  const ctx = new AudioContext();
  let node: AudioWorkletNode | undefined;
  let done: (() => void) | undefined;
  try {
    await ctx.audioWorklet.addModule('/mic.mjs');
    node = new AudioWorkletNode(ctx, 'live-mic');
    node.port.onmessage = ({data}) => data === 'stopped' ? done?.() : onPCM(data);
    ctx.createMediaStreamSource(stream).connect(node).connect(ctx.destination);
    await ctx.resume();
  } catch (error) { void ctx.close(); throw error; }
  const worklet = node;
  return {
    stop: () => new Promise<void>(resolve => { done = resolve; worklet.port.postMessage('stop'); }),
    close: () => { done?.(); worklet.port.onmessage = null; worklet.disconnect(); void ctx.close(); },
  };
}
