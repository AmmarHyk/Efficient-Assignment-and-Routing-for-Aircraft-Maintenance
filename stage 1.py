# -*- coding: utf-8 -*-
"""
Created on Tue Oct 28 15:46:40 2025

@author: ammar
"""

import pandas as pd
from gurobipy import Model, GRB




HUBS_FILE = "hubs_list.csv"
AIR_FILE = "aircraft_list.csv"
COST_FILE = "deployment_costs_v2_opportunity.csv"
OUTPUT_FILE = "stage1_assignment_output.csv"


# Load data
hubs_df = pd.read_csv(HUBS_FILE)
air_df = pd.read_csv(AIR_FILE)
c_df = pd.read_csv(COST_FILE)

K = len(hubs_df)
M = len(air_df)

print(f"Loaded data: {K} hubs, {M} aircraft")

H = list(hubs_df["hub_id"])
A = list(air_df["air_id"])

# Build cost dictionary c[k,i]
c = {}
for _, row in c_df.iterrows():
    k_name = row["hub"]
    k = hubs_df[hubs_df["name"] == k_name].iloc[0]["hub_id"]
    for i in A:
        col_name = f"air_{i}"  # make sure this matches CSV header
        if col_name not in row:
            raise KeyError(f"Column {col_name} not found in cost CSV.")
        c[k, i] = float(row[col_name])  # force float conversion

# Create model
model = Model("Stage1_Assignment")

# Decision variables x[k,i] = 1 if hub k is assigned to aircraft i
x = model.addVars(H, A, vtype=GRB.BINARY, name="x")

# Objective: minimize total deployment cost
model.setObjective(sum(c[k, i] * x[k, i] for k in H for i in A), GRB.MINIMIZE)

# Constraints
# Each aircraft gets exactly one team
model.addConstrs((sum(x[k, i] for k in H) == 1 for i in A), "Aircraft_Assign")

# Each team assigned to at most one aircraft
model.addConstrs((sum(x[k, i] for i in A) <= 1 for k in H), "Team_Limit")

# Solve
model.optimize()

# Extract and print results
assignments = []
print("\nOptimal Team Assignments:")
for k in H:
    for i in A:
        if x[k, i].X > 0.5:
            hub_name = hubs_df.loc[hubs_df["hub_id"] == k, "name"].values[0]
            air_name = air_df.loc[air_df["air_id"] == i, "name"].values[0]
            cost_val = c[k, i]
            print(f"Team from {hub_name} -> Aircraft at {air_name} (cost={cost_val:.0f})")
            assignments.append((k, hub_name, i, air_name, cost_val))

print(f"\nTotal Deployment Cost: {model.ObjVal:.0f}")

# Save results for Stage 2
assignment_df = pd.DataFrame(assignments, columns=["hub_id", "hub", "air_id", "airport", "cost"])
assignment_df.to_csv(OUTPUT_FILE, index=False)

print(f"\nAssignment results saved to: {OUTPUT_FILE}")
