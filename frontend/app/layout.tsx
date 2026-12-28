import type {Metadata} from "next";
import "./globals.css";
export const metadata:Metadata={title:"ProofMesh · Agent Network",description:"Evidence-backed autonomous collaboration, trust and human oversight."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
