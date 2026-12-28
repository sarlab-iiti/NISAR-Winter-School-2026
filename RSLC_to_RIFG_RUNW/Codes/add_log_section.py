from ruamel.yaml import YAML

path = "config/nepal_insar.yaml"
yaml = YAML()

with open(path) as f:
    cfg = yaml.load(f)

groups = cfg["runconfig"]["groups"]

groups["logging"] = {
    "path": "/mnt/d/Tarun/NISAR_TUTORIAL/logs/nisar_insar.log",
    "write_mode": "w"
}

with open(path, "w") as f:
    yaml.dump(cfg, f)

print("Logging configuration added:")
print(groups["logging"])
