# Efficient-Assignment-and-Routing-for-Aircraft-Maintenance

Aviation Optimization: Maintenance Assignment & Routing

This repository contains the data and Python code for solving a two-stage theoretical logistics optimization problem for a Turkish domestic aviation operator. The solution uses Mixed-Integer Linear Programming (MILP) with the Gurobi solver to determine the most cost-effective plan for aircraft maintenance and inspection.

1. Problem Description

A major Turkish domestic aviation operator needs to deploy mobile maintenance teams to service $M = 8$ aircraft at different domestic airports overnight. These aircraft require an urgent, specialized maintenance check.

The operator has $K = 12$ specialized maintenance teams stationed at 12 different hub airports across the country. After maintenance is complete, a single Quality Assurance (QA) inspector must fly from the operator's Headquarters (HQ) in the Istanbul region, visit all 8 serviced airports, and return to HQ.

This operation is broken into two distinct stages:

Stage 1: Team Assignment

The operator must decide which 8 of the 12 available teams to assign to the 8 aircraft on a one-to-one basis. The decision is based on a complex cost structure:

Flight Cost: Flying a team from its home hub to an aircraft's location incurs a known positioning cost.

Opportunity Cost: If a team is already stationed at the same airport as an aircraft, they are not "free." Assigning this local team to the specialized task disrupts their regular maintenance schedule, incurring a fixed "opportunity cost" (e.g., $250). This cost may be higher than the cost of flying in an idle team from a nearby hub.

The objective of Stage 1 is to minimize the total deployment cost by finding the optimal trade-off between flight costs and opportunity costs.

Stage 2: Inspector Routing

Based on the 8 airport locations finalized in Stage 1, a travel route for the single QA inspector must be planned.

The route must start at the HQ (Istanbul).

It must visit each of the 8 serviced airports exactly once.

It must end by returning to the HQ.

The objective of Stage 2 is to minimize the total flight distance traveled by the inspector.

2. Solution Approach

Both stages of this problem are solved as Mixed-Integer Linear Programs (MILPs).

Stage 1: Assignment Problem

This stage is modeled as a classic Assignment Problem. It is a special case of an MILP designed to find the minimum cost one-to-one matching between two sets. We find the optimal assignment by matching the set of $M=8$ aircraft to a subset of the $K=12$ available teams, minimizing the total cost function (which includes both flight and opportunity costs).

Stage 2: Traveling Salesperson Problem (TSP)

This stage is a classic Traveling Salesperson Problem (TSP), one of the most well-known problems in combinatorial optimization. The goal is to find the shortest possible "tour" that visits a set of nodes exactly once. We solve this using an MILP formulation, specifically the Miller-Tucker-Zemlin (MTZ) formulation, which uses auxiliary variables to effectively prevent disconnected "subtours" in the solution.

3. Mathematical Formulation

Stage 1: Team Assignment (Assignment Problem)

Sets:

$K$: Set of $K=12$ available maintenance teams (at their hubs).

$M$: Set of $M=8$ aircraft (at their airports).

Parameters:

$C_{ki}$: The cost of deploying team $k \in K$ to aircraft $i \in M$. This value is $250$ if $k$ and $i$ are at the same location (opportunity cost) and the flight cost otherwise.

Decision Variables:

$x_{ki} \in \{0, 1\}$: Equals 1 if team $k$ is assigned to aircraft $i$, 0 otherwise.

Objective: Minimize Total Deployment Cost

$$\text{Minimize} \quad Z_1 = \sum_{k \in K} \sum_{i \in M} C_{ki} \cdot x_{ki}
$$
**Subject to Constraints:**

1.  **Assign One Team Per Aircraft:** Each aircraft $i$ must be assigned exactly one team.$$

$$\\sum\_{k \\in K} x\_{ki} = 1 \\quad \\forall i \\in M
$$
$$


2.Use Each Team At Most Once: Each team $k$ can be assigned to at most one aircraft.

$$\\ \sum\_{i \in M} x\_{ki} \leq 1 \quad \forall k \in K$$



Stage 2: Inspector Routing (Traveling Salesperson Problem)

Sets:

$N = \{0, 1, \dots, M\}$: The set of all nodes to visit, where node $0$ is the HQ and nodes $\{1, \dots, M\}$ are the 8 aircraft airports from Stage 1.

Parameters:

$D_{pq}$: The flight distance between any two nodes $p, q \in N$.

Decision Variables:

$y_{pq} \in \{0, 1\}$: Equals 1 if the inspector flies directly from node $p$ to node $q$, 0 otherwise.

$u_p \geq 0$: A continuous auxiliary variable for each node $p \in \{1, \dots, M\}$ used to track the order of visits and prevent subtours.

Objective: Minimize Total Travel Distance


$$\text{Minimize} \quad Z_2 = \sum_{p \in N} \sum_{q \in N, q \neq p} D_{pq} \cdot y_{pq}
$$
**Subject to Constraints:**

1.  **Leave Each Node Once:** The inspector must fly *out* of each node exactly once.$$

$$\\sum\_{q \\in N, q \\neq p} y\_{pq} = 1 \\quad \\forall p \\in N
$$
$$


2.Enter Each Node Once: The inspector must fly into each node exactly once.

$$\\ \sum\_{p \in N, p \neq q} y\_{pq} = 1 \quad \forall q \in N$$



3.Subtour Elimination (MTZ Constraints): Prevents disconnected loops.

$$\\ u\_p - u\_q + 1 \leq M \cdot (1 - y\_{pq}) \quad \forall p, q \in {1, \dots, M}, p \neq q$$

4. Solution Results

The solution was successfully executed, yielding optimal results for both stages. All Python scripts and source .csv data files used to generate these results are available in this repository.

Stage 1: Optimal Team Assignment

The model successfully found the minimum cost assignment, balancing flight costs against the $250.00$ opportunity cost for using local teams. The final optimized solution resulted in a Total Deployment Cost of $1,556.00.

The solution clearly demonstrates the cost-saving trade-offs. For example, to service the aircraft at Izmir, the model chose to fly in the team from Bodrum / Milas (Cost: 180.00), as this was cheaper than using the local Izmir team, which would have incurred an opportunity cost of $250.00$.

The final optimal assignments were:

Team from Istanbul (European) -> Aircraft at Istanbul (Sabiha) (cost=54)

Team from Izmir (Adnan Menderes) -> Aircraft at Bodrum (cost=200)

Team from Antalya -> Aircraft at Antalya (cost=250)

Team from Adana -> Aircraft at Kayseri (cost=227)

Team from Bodrum / Milas -> Aircraft at Izmir (cost=180)

Team from Trabzon -> Aircraft at Erzurum (cost=207)

Team from Gaziantep -> Aircraft at Adana (cost=204)

Team from Erzurum -> Aircraft at Trabzon (cost=235)

Total Deployment Cost: 1556

Stage 2: Optimal Inspector Route

Using the 8 airport locations from the Stage 1 solution, the Traveling Salesperson Problem (TSP) model found the shortest possible route for the QA inspector.

The solution starts at the HQ (Istanbul), visits all 8 unique airport locations, and returns to the HQ. The complete, ordered route is saved in stage2_inspector_route.csv and visualized in the interactive map stage2_inspector_route_map.html.

The final optimal route is:

Inspector optimal route (ordered):

0: HQ (41.0082, 28.9784)

5: Izmir (38.4200, 27.1400)

2: Bodrum (37.0400, 27.4300)

3: Antalya (36.9000, 30.7000)

7: Adana (37.0000, 35.3300)

4: Kayseri (38.7300, 35.4900)

6: Erzurum (39.9100, 41.2700)

8: Trabzon (41.0000, 39.7200)

1: Istanbul (Sabiha) (40.9000, 29.3100)

0: HQ (41.0082, 28.9784)

Total inspector distance (km): 2975.6


All source data (.csv files) and Python solver scripts (.py) are included in this repository. The scripts are designed to be run in sequence to fully reproduce these findings.
