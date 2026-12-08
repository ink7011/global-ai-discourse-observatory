import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return { name: "Global AI Discourse Observatory", short_name: "Observatory", description: "Mapping the global AI discourse.", start_url: "/", display: "standalone", background_color: "#f7f8fa", theme_color: "#17263f" };
}
