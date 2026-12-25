import type { MetadataRoute } from "next";
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "DayForge", short_name: "DayForge", id: "/", start_url: "/", display: "standalone",
    background_color: "#f1eee7", theme_color: "#0d0d0d",
    icons: [192, 512].map(s => ({ src: `/icon-${s}.png`, sizes: `${s}x${s}`, type: "image/png", purpose: "any" })),
  };
}
