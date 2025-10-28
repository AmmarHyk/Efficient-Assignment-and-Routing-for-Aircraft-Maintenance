# -*- coding: utf-8 -*-
"""
Created on Tue Oct 28 16:27:18 2025

@author: ammar
"""

import pandas as pd
import numpy as np
from gurobipy import Model, GRB
import folium
from folium.features import DivIcon
import webbrowser
import os


# Input files (produced by stage 1 and earlier generation)
ASSIGNMENT_FILE = "stage1_assignment_output.csv"      # from Stage 1 (hub_id, hub, air_id, airport, cost)
AIR_FILE        = "aircraft_list.csv"                # (air_id, name, lat, lon) columns expected: air_id,name,lat,lon
DIST_FILE       = "inspector_distances_d_uv.csv"     # node_0,node_1,... node column plus M+1 rows

# Outputs
ROUTE_CSV_OUT   = "stage2_inspector_route.csv"
MAP_HTML_OUT    = "stage2_inspector_route_map.html"


# HQ coordinates 
HQ_COORDS = (41.0082, 28.9784)   # (lat, lon) -- Istanbul region


assign_df = pd.read_csv(ASSIGNMENT_FILE)
air_df = pd.read_csv(AIR_FILE)
d_df = pd.read_csv(DIST_FILE)

# Basic checks
print("Files loaded.")
print(f"Assignment rows: {len(assign_df)}")
print(f"Aircraft rows: {len(air_df)}")
print(f"Distance matrix rows: {len(d_df)}")


assigned_air_ids = list(assign_df["air_id"].astype(int))
# Preserve the order in assignment_df (or sort as you like)
print("Assigned aircraft IDs (in assignment order):", assigned_air_ids)

# Build nodes list for TSP: mapping index -> (label, lat, lon)
# TSP node indices: 0 = HQ, 1..m = assigned aircraft (in assigned_air_ids order)
nodes = []
nodes.append(("HQ", HQ_COORDS[0], HQ_COORDS[1]))   # node 0

# Map air_id -> lat/lon from air_df
air_coords = {int(r["air_id"]): (float(r["lat"]), float(r["lon"]), r.get("name", "")) for _, r in air_df.iterrows()}

for aid in assigned_air_ids:
    if aid not in air_coords:
        raise KeyError(f"air_id {aid} from assignment not found in aircraft file.")
    lat, lon, name = air_coords[aid][0], air_coords[aid][1], air_coords[aid][2]
    nodes.append((name, lat, lon))

m = len(nodes) - 1   # number of airports to visit
print(f"TSP will include {m} airports (+ HQ) -> total nodes = {m+1}")

# Build distance matrix for these nodes using the provided inspector distances d_df


# Build mapping: aircraft_list order => node index in d_df
air_order = list(air_df["air_id"].astype(int))
airid_to_nodeidx = {}
for pos, aid in enumerate(air_order, start=1):
    airid_to_nodeidx[aid] = pos  # node index in d_df (1..M)

dist = np.zeros((m+1, m+1))
tsp_to_didx = []
tsp_to_didx.append(0)  # HQ is node_0 in d_df
for aid in assigned_air_ids:
    orig_idx = airid_to_nodeidx[aid]
    tsp_to_didx.append(orig_idx)

# Fill dist
node_cols = [c for c in d_df.columns if c.startswith("node_")]
if len(node_cols) == 0:
    raise ValueError("Distance CSV doesn't have expected node_... columns.")
d_mat = d_df[node_cols].values.astype(float)  # rows x cols

for i, di in enumerate(tsp_to_didx):
    for j, dj in enumerate(tsp_to_didx):
        dist[i, j] = d_mat[di, dj] if i != j else 0.0


# Build and solve TSP with Gurobi (with MTZ)
model = Model("Inspector_TSP")


# binary arc variables z[i,j] for i!=j over 0..m
z = {}
for i in range(m+1):
    for j in range(m+1):
        if i == j:
            continue
        z[i, j] = model.addVar(vtype=GRB.BINARY, name=f"z_{i}_{j}")

# MTZ continuous variables u[1..m] (for nodes 1..m only)
u = {}
for i in range(1, m+1):
    u[i] = model.addVar(lb=1, ub=m, vtype=GRB.CONTINUOUS, name=f"u_{i}")

# objective
model.setObjective(sum(dist[i, j] * z[i, j] for i, j in z.keys()), GRB.MINIMIZE)

# degree constraints
# from each node, exactly one outgoing (except none for self)
model.addConstrs((sum(z[i, j] for j in range(m+1) if j != i) == 1 for i in range(m+1)), name="out_deg")
# to each node, exactly one incoming
model.addConstrs((sum(z[i, j] for i in range(m+1) if i != j) == 1 for j in range(m+1)), name="in_deg")

# MTZ subtour elimination for i,j in 1..m
for i in range(1, m+1):
    for j in range(1, m+1):
        if i == j:
            continue
        # u_i - u_j + m * z_ij <= m-1
        model.addConstr(u[i] - u[j] + m * z[i, j] <= m - 1)

model.optimize()


# Extract tour: start at 0, follow z variables
# Build adjacency map
succ = {}
for i in range(m+1):
    for j in range(m+1):
        if i == j:
            continue
        if z[i, j].X > 0.5:
            succ[i] = j

# Reconstruct route order
route = [0]
current = 0
while True:
    nxt = succ.get(current)
    if nxt is None:
        break
    if nxt == 0:
        route.append(0)
        break
    route.append(nxt)
    current = nxt
    if len(route) > (m+2)*2:
        # safety
        print("Route reconstruction looped unexpectedly.")
        break

# Convert route indices to node names and coords
route_nodes = []
for idx in route:
    name, lat, lon = nodes[idx]
    route_nodes.append({"idx": idx, "name": name, "lat": lat, "lon": lon})

# Compute total distance from objective (or recompute)
total_dist = sum(dist[i, j] * (1 if z[i, j].X > 0.5 else 0) for i, j in z.keys())

# Print result
print("\nInspector optimal route (ordered):")
for r in route_nodes:
    print(f"{r['idx']}: {r['name']} ({r['lat']:.4f}, {r['lon']:.4f})")
print(f"\nTotal inspector distance (km): {total_dist:.1f}")

# Save route to CSV (ordered)
route_df = pd.DataFrame(route_nodes)
route_df["order"] = list(range(len(route_nodes)))
route_df.to_csv(ROUTE_CSV_OUT, index=False)
print(f"Saved route CSV to: {ROUTE_CSV_OUT}")


# Visualization with folium (OpenStreetMap)
# Center map on HQ
center_lat = HQ_COORDS[0]
center_lon = HQ_COORDS[1]
mmap = folium.Map(location=[center_lat, center_lon], zoom_start=6)

# Add markers and labels
for node in route_nodes:
    if node["idx"] == 0:
        icon = folium.Icon(color="red", icon="home")
        folium.Marker([node["lat"], node["lon"]], tooltip=f"HQ: {node['name']}", icon=icon).add_to(mmap)
    else:
        icon = folium.Icon(color="blue", icon="wrench")
        folium.Marker([node["lat"], node["lon"]],
                      tooltip=f"{node['name']}",
                      icon=icon).add_to(mmap)
    # add order label
    folium.map.Marker(
        [node["lat"], node["lon"]],
        icon=DivIcon(
            icon_size=(150,36),
            icon_anchor=(0,0),
            html=f'<div style="font-size:12px;color:black;"><b>{route_nodes.index(node)}</b></div>',
        )
    ).add_to(mmap)

# Draw arcs (directed) following route segments
coords = [(n["lat"], n["lon"]) for n in route_nodes]
# Draw polylines between consecutive nodes
for i in range(len(coords)-1):
    seg = [coords[i], coords[i+1]]
    folium.PolyLine(seg, weight=3, opacity=0.8).add_to(mmap)
# Optionally draw arrowheads using small circle markers along segment midpoints
for i in range(len(coords)-1):
    lat1, lon1 = coords[i]
    lat2, lon2 = coords[i+1]
    mid = ((lat1+lat2)/2, (lon1+lon2)/2)
    folium.CircleMarker(location=mid, radius=3, color="black", fill=True).add_to(mmap)

# Save map to HTML
mmap.save(MAP_HTML_OUT)
print(f"Saved interactive map to: {MAP_HTML_OUT}")

# Optionally open in default browser
try:
    webbrowser.open('file://' + os.path.realpath(MAP_HTML_OUT))
except Exception:
    pass

