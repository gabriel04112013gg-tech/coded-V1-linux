import { Plugin } from "@opencode/plugin"

// Parte servidor: apenas para o pacote ser descoberto como plugin completo.
// Toda a interface vive em ./tui.ts.
export default Plugin.define({
  id: "settings-hub",
  setup() {},
})
