"""Local filesystem capacity; never infer daemon filesystem identity."""
import os
import shutil

def filesystem(path, threshold=90):
    if type(threshold) is not int or not 1 <= threshold <= 100:
        raise ValueError("threshold must be between 1 and 100")
    report = {"source":"live-local","scope":"caller-filesystem","status":"UNKNOWN",
              "bytes":{"status":"UNKNOWN"},"inodes":{"status":"UNKNOWN"},"findings":[],
              "note":"Caller OS filesystem only; Docker daemon/VM/volume identity is not verified."}
    try:
        usage = shutil.disk_usage(path)
        if usage.total > 0 and 0 <= usage.free <= usage.total:
            used_pct = 100 * (usage.total - usage.free) / usage.total
            report["bytes"] = {"status":"WARN" if used_pct >= threshold else "OK",
                               "total":usage.total,"free":usage.free,
                               "used_percent":round(used_pct,2)}
            if used_pct >= threshold:
                report["findings"].append("LOCAL_CAPACITY_THRESHOLD")
    except (OSError, ValueError):
        pass
    statvfs = getattr(os,"statvfs",None)
    if statvfs is not None:
        try:
            stats = statvfs(path)
            if stats.f_files > 0 and 0 <= stats.f_favail <= stats.f_files:
                used_pct = 100 * (stats.f_files - stats.f_favail) / stats.f_files
                report["inodes"] = {"status":"WARN" if used_pct >= threshold else "OK",
                                    "total":stats.f_files,"available":stats.f_favail,
                                    "unavailable_percent":round(used_pct,2)}
                if used_pct >= threshold:
                    report["findings"].append("LOCAL_INODE_THRESHOLD")
        except (OSError, ValueError):
            pass
    states = [report[k]["status"] for k in ("bytes","inodes")]
    report["status"] = "WARN" if "WARN" in states else "OK" if all(s=="OK" for s in states) else "UNKNOWN"
    return report
