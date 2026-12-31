from . import train_behaviour, train_gnn, train_text

if __name__ == "__main__":
    for module in (train_behaviour, train_text, train_gnn):
        report = module.main([])
        print(f"\n== {module.__name__} ({report['data_source']})")
        for name, m in report["models"].items():
            print(f"{name:22s}", m.get("status") or f"P={m['precision']} R={m['recall']} F1={m['f1']} FPR={m['false_positive_rate']}")
        if "group_level" in report:
            print("group level", report["group_level"])
