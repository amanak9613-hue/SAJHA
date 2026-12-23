import {defineConfig} from "vite"
import tailwindcss from "@tailwindcss/vite"
export default defineConfig({plugins:[tailwindcss()],server:{proxy:{"/api":"http://127.0.0.1:5191","/media":"http://127.0.0.1:5191"}}})
