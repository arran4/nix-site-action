{ nixpkgs, root, systemsJson }:
let
  evaluate = system:
    let
      # Relax eligibility only to inspect metadata; installation remains subject
      # to the consumer's normal Nixpkgs configuration.
      pkgs = import nixpkgs {
        localSystem = { inherit system; };
        config = { allowBroken = true; allowUnsupportedSystem = true; allowUnfree = true; };
      };
      packages = import (root + "/default.nix") { inherit pkgs; };
      licenseName = license: if builtins.isString license then license
        else license.spdxId or (license.shortName or "");
      licenses = value: map licenseName (if builtins.isList value then value else [ value ]);
      sourceName = value: value.shortName or "unknown";
    in assert pkgs.stdenv.hostPlatform.system == system;
    builtins.mapAttrs (name: package: {
      version = package.version or "";
      description = package.meta.description or "";
      homepage = package.meta.homepage or "";
      licenses = licenses (package.meta.license or []);
      sourceProvenance = map sourceName (package.meta.sourceProvenance or []);
      broken = package.meta.broken or false;
      available = if package.meta ? platforms then pkgs.lib.meta.availableOn pkgs.stdenv.hostPlatform package else null;
    }) packages;
in builtins.listToAttrs (map (system: { name = system; value = evaluate system; }) (builtins.fromJSON systemsJson))
