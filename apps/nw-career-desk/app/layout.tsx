import type {Metadata} from 'next';import './globals.css';
export const metadata:Metadata={title:'NW Career Desk | ネットワーク実務への行動管理',description:'応募判断・検証成果物・面接準備・選考進捗を一元管理'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="ja"><body>{children}</body></html>}
