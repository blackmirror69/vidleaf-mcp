import { readFileSync } from "node:fs";

const manifest = JSON.parse(readFileSync(new URL("./tools.json", import.meta.url), "utf8"));
export const TOOLS = manifest.tools;
export const PROMPTS = manifest.prompts;
export const RESOURCES = manifest.resources;
