import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  test: {
    env: {
      NEXT_PUBLIC_LOCALE: "en-GH",
      NEXT_PUBLIC_MAP_LINK: "https://map.test/",
      NEXT_PUBLIC_MAP_TILES: "https://map.test/",
    },
  },
});
