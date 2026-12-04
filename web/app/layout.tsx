import type {Metadata} from 'next';
import type {ReactNode} from 'react';
import './globals.css';

export const metadata: Metadata = {
  title: 'PhoWhisper Live',
  description: 'Live Vietnamese transcription from your microphone.',
};

export default function Layout({children}: {children: ReactNode}) {
  return <html lang="en"><body className="min-h-dvh font-sans text-ink antialiased">{children}</body></html>;
}
