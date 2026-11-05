"""Optional smaller view; prose and every decision-bearing field stay intact."""

from copy import deepcopy


def compact_result(result):
    data = deepcopy(result)
    omitted = []
    governance_fields = {
        "record_schema",
        "rule_id",
        "capability",
        "kind",
        "scope",
        "review_status",
        "semantic_verified_at",
        "reviewer",
        "confidence",
        "conflicts",
        "gate_reasons",
        "source_context",
        "runtime_evidence",
        "withdrawn",
        "last_check",
    }
    page_fields = {
        "id",
        "slug",
        "title",
        "version",
        "status",
        "page_type",
        "summary",
        "content",
        "knowledge_base_id",
    }

    def walk(value, path=""):
        if isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, path + "/" + str(index))
        elif isinstance(value, dict):
            for key in list(value):
                child_path = path + "/" + key
                child = value[key]
                if key == "governance" and isinstance(child, dict):
                    removed = sorted(set(child) - governance_fields)
                    if removed:
                        omitted.append({"path": child_path, "fields": removed})
                        value[key] = {
                            k: v for k, v in child.items() if k in governance_fields
                        }
                elif key == "page" and isinstance(child, dict):
                    removed = sorted(set(child) - page_fields)
                    if removed:
                        omitted.append({"path": child_path, "fields": removed})
                        value[key] = {
                            k: v for k, v in child.items() if k in page_fields
                        }
                elif key == "observed" and path.endswith(
                    ("/local_check", "/check", "/last_check")
                ):
                    omitted.append({"path": child_path, "purpose": "完整指纹明细"})
                    del value[key]
                    continue
                elif key == "edges" and path.endswith("/related_check"):
                    omitted.append(
                        {
                            "path": child_path,
                            "purpose": "逐条关联诊断；issues与检查边界保留",
                        }
                    )
                    del value[key]
                    continue
                walk(value.get(key), child_path)

    walk(data)
    data["output_view"] = "compact"
    data["omitted_diagnostics"] = omitted
    data["diagnostic_reading"] = (
        "重复同一命令并使用 --view diagnostic 获取省略项；未省略或裁剪业务正文。"
    )
    return data
