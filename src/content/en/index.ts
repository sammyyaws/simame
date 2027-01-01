import { base } from "./base";
import { customer } from "./customer";
import { staff } from "./staff";

/** All English text. To add a language, copy this folder and translate the values. */
export const en = { ...base, ...customer, ...staff };
