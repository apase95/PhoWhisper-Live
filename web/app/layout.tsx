import type {Metadata} from 'next';
import type {ReactNode} from 'react';
import './globals.css';

export const metadata: Metadata = {
  title: 'PhoWhisper Live',
  description: 'Chép lời tiếng Việt trực tiếp từ micro.',
};

export default function Layout({children}: {children: ReactNode}) {
  return <html lang="vi"><body className="min-h-dvh font-sans text-ink antialiased">{children}</body></html>;
}
