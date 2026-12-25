#!/usr/bin/env python3
"""Read-only hardware inventory and health over the Redfish standard (GET requests only).
  python3 redfish_inventory.py --simulate                                   practice without hardware
  RF_USER=reader RF_PASSWORD=... python3 redfish_inventory.py --ca company-ca.pem 192.0.2.50 192.0.2.51
Exit code: 0 = all OK, 1 = something needs attention, 2 = a server could not be read.
The simulator uses invented data and follows the public standard. It is not a copy of any vendor's product."""
import argparse, base64, json, os, ssl, sys, threading, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OK, WARN, CRIT = ({"State": "Enabled", "Health": h} for h in ("OK", "Warning", "Critical"))
SIM = {
    "/redfish/v1/": {"Systems": {"@odata.id": "/redfish/v1/Systems"}, "Chassis": {"@odata.id": "/redfish/v1/Chassis"}, "Managers": {"@odata.id": "/redfish/v1/Managers"}},
    "/redfish/v1/Systems": {"Members": [{"@odata.id": "/redfish/v1/Systems/Self"}]},
    "/redfish/v1/Systems/Self": {"Model": "LAB-SIM 2U", "SerialNumber": "SIM000123", "PowerState": "On", "BiosVersion": "1.02", "Status": {"State": "Enabled", "HealthRollup": "Critical"},
        "ProcessorSummary": {"Count": 2, "Model": "Simulated CPU"}, "MemorySummary": {"TotalSystemMemoryGiB": 256}, "Memory": {"@odata.id": "/redfish/v1/Systems/Self/Memory"}, "Storage": {"@odata.id": "/redfish/v1/Systems/Self/Storage"}},
    "/redfish/v1/Systems/Self/Memory": {"Members": [{"@odata.id": f"/redfish/v1/Systems/Self/Memory/{i}"} for i in (1, 2)]},
    "/redfish/v1/Systems/Self/Memory/1": {"Name": "DIMM 010", "CapacityMiB": 131072, "Status": OK}, "/redfish/v1/Systems/Self/Memory/2": {"Name": "DIMM 020", "CapacityMiB": 131072, "Status": WARN},
    "/redfish/v1/Systems/Self/Storage": {"Members": [{"@odata.id": "/redfish/v1/Systems/Self/Storage/R1"}]},
    "/redfish/v1/Systems/Self/Storage/R1": {"Name": "RAID card 1", "Status": OK, "Drives": [{"@odata.id": f"/redfish/v1/Chassis/1/Drives/{i}"} for i in (4, 5)]},
    "/redfish/v1/Chassis/1/Drives/4": {"Name": "Disk slot 4", "SerialNumber": "SIMDISK4", "CapacityBytes": 1.2e12, "Status": OK}, "/redfish/v1/Chassis/1/Drives/5": {"Name": "Disk slot 5", "SerialNumber": "SIMDISK5", "CapacityBytes": 1.2e12, "Status": CRIT},
    "/redfish/v1/Chassis": {"Members": [{"@odata.id": "/redfish/v1/Chassis/1"}]}, "/redfish/v1/Chassis/1": {"Name": "Chassis", "Status": OK, "Power": {"@odata.id": "/redfish/v1/Chassis/1/Power"}, "Thermal": {"@odata.id": "/redfish/v1/Chassis/1/Thermal"}},
    "/redfish/v1/Chassis/1/Power": {"PowerSupplies": [{"Name": "PSU 1", "Status": OK}, {"Name": "PSU 2", "Status": OK}]},
    "/redfish/v1/Chassis/1/Thermal": {"Temperatures": [{"Name": "Inlet", "ReadingCelsius": 24, "Status": OK}], "Fans": [{"Name": "Fan 1", "Status": OK}, {"Name": "Fan 2", "Status": OK}]},
    "/redfish/v1/Managers": {"Members": [{"@odata.id": "/redfish/v1/Managers/BMC"}]}, "/redfish/v1/Managers/BMC": {"Name": "Manager", "FirmwareVersion": "3.10", "Status": OK}}


class Sim(BaseHTTPRequestHandler):
    def do_GET(self):
        body = SIM.get(self.path) or SIM.get(self.path + "/"); data = json.dumps(body or {"error": "not found"}).encode()
        self.send_response(200 if body else 404); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass


class Server:
    def __init__(self, base, user, password, ca):
        self.base, self.auth = base, "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()
        self.open = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca))).open
    def get(self, link):
        path = link["@odata.id"] if isinstance(link, dict) else link
        with self.open(urllib.request.Request(self.base + path, headers={"Authorization": self.auth, "Accept": "application/json"}), timeout=15) as r: return json.load(r)
    def members(self, link): return [self.get(m) for m in self.get(link).get("Members", [])] if link else []


def health(x): return (x.get("Status") or {}).get("Health") or (x.get("Status") or {}).get("HealthRollup") or "unknown"


def report(s):
    root, parts = s.get("/redfish/v1/"), []
    for y in s.members(root.get("Systems")):
        print(f"{y.get('Model')} | SN {y.get('SerialNumber')} | power {y.get('PowerState')} | BIOS {y.get('BiosVersion')} | {(y.get('ProcessorSummary') or {}).get('Count')} CPU | {(y.get('MemorySummary') or {}).get('TotalSystemMemoryGiB')} GiB | overall {health(y)}")
        parts += s.members(y.get("Memory"))
        for st in s.members(y.get("Storage")): parts += [st] + [s.get(d) for d in st.get("Drives", [])]
    for c in s.members(root.get("Chassis")):
        for key, lists in (("Power", ["PowerSupplies"]), ("Thermal", ["Fans", "Temperatures"])):
            if c.get(key): d = s.get(c[key]); parts += [p for l in lists for p in d.get(l, [])]
    for m in s.members(root.get("Managers")): print(f"management controller firmware {m.get('FirmwareVersion')}")
    present = [p for p in parts if (p.get("Status") or {}).get("State") != "Absent"]; bad = [p for p in present if health(p) != "OK"]
    print(f"{len(present)} components read, {len(present) - len(bad)} OK")
    for p in sorted(bad, key=lambda p: health(p) != "Critical"): print(f"  {health(p):9} {p.get('Name')}  {('SN ' + p['SerialNumber']) if p.get('SerialNumber') else ''}".rstrip())
    return bool(bad)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("host", nargs="*"); a.add_argument("--ca"); a.add_argument("--simulate", action="store_true"); a = a.parse_args()
    targets = [f"https://{h}" for h in a.host]
    if a.simulate: srv = ThreadingHTTPServer(("127.0.0.1", 0), Sim); threading.Thread(target=srv.serve_forever, daemon=True).start(); targets = [f"http://127.0.0.1:{srv.server_port}"]; print("SIMULATED DATA")
    if not targets: raise SystemExit("give a host or --simulate")
    code = 0
    for t in targets:
        if not a.simulate: print("==", t)
        try: code = max(code, int(report(Server(t, os.environ.get("RF_USER", ""), os.environ.get("RF_PASSWORD", ""), a.ca))))
        except (OSError, ValueError, KeyError) as e: print(f"  cannot read: {type(e).__name__}: {e}"); code = 2
    return code


if __name__ == "__main__": sys.exit(main())
