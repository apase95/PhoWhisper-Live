import Ajv from "ajv";
import schema from "./live-v1.schema.json";
import settings from "./live-v1.settings.json";

const validate = new Ajv({strict: false}).compile(schema);
export function allows(state: string, sender: "client" | "server", kind: string) {
  return (settings.states[state as keyof typeof settings.states]?.[sender] as string[] | undefined)?.includes(kind) ?? false;
}
export function valid(state: string, sender: "client" | "server", message: unknown) {
  return validate(message) && allows(state, sender, (message as {type: string}).type);
}
export function validPCM(state: string, length: number) {
  return allows(state, "client", "pcm") && length > 0 && length <= settings.max_frame_bytes && length % 2 === 0;
}
