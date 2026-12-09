import {existsSync, readFileSync} from "node:fs";
import {parseEnv} from "node:util";

const envFile = new URL("../../.env", import.meta.url);
const settings = existsSync(envFile) ? parseEnv(readFileSync(envFile, "utf8")) : {};
export default {
  output: "standalone",
  env: {NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || settings.NEXT_PUBLIC_API_URL || "http://localhost:8000"},
};
