{ pkgs }: {
  demo = pkgs.runCommand "demo-1.0" {
    meta = {
      description = "Fixture package";
      license = pkgs.lib.licenses.mit;
      sourceProvenance = [ pkgs.lib.sourceTypes.fromSource ];
      platforms = [ "x86_64-linux" "aarch64-linux" ];
      broken = pkgs.stdenv.hostPlatform.system == "aarch64-linux";
    };
    version = "1.0";
  } "mkdir -p $out";
}
