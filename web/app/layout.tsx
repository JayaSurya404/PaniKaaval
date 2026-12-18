import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import "leaflet/dist/leaflet.css";
import "./style.css";
export const metadata = {
  title: "PaniKaaval · Frost watch",
  description: "Crop-specific frost warnings for Nilgiris farms",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
