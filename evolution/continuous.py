"""Continuous evolution: no generations, no chosen parents. Natural selection only.

A creature old enough (MATURITY_AGE) with enough energy (REPRO_THRESHOLD) gives birth: it loses REPRO_COST, its
newborn starts with REPRO_CHILD_ENERGY and inherits its genome with a mutation. A creature dies of hunger
(energy 0) or of old age (AGE_MAX). POP_MAX is only a computing cap: births it blocks are counted (cap_blocked),
a run where the cap regulates the population does not show natural regulation.
An extinction ends the run.

Measures: one line of timeline.csv every SAMPLE_TICKS ticks (see SAMPLE_HEADER).
"""
import csv
import math
import os
import statistics
import time
import zipfile

import numpy as np

import config
from brain.profiles import IS_PREDATOR, PROFILES, new_brain
from core.food import kind_position
from core.world import World
from evolution.mutation import mutate

FOOD_UPDATE_TICKS = 60   # How often the food level follows the population (ContinuousSimulation.update_food)

SAMPLE_HEADER = ["tick", "population", "births", "deaths_hunger", "deaths_age", "mean_age_at_death",
                 "mean_lineage_gen", "max_lineage_gen", "food_rate", "poison_rate", "mean_speed", "mean_energy",
                 "cap_blocked", "food_available", "mean_size", "size_std", "min_size", "max_size",
                 "blind_frac", "blind_speed", "blind_turn", "food_sources"]
# Then one column per species of the run: pop__<profile> (living creatures of that species)
# With two kinds of food (FOOD_TYPES = 2): mean diet, share of specialists of kind 0 (diet < 0.25) and of kind 1
# (> 0.75), then the mean diet of each species: diet__<profile>. With 3 or 4 kinds, also the share of specialists of
# each kind: diet_kind<k> (diet within a quarter of the gap between kinds from k / (FOOD_TYPES - 1))
DIET_HEADER = ["diet_mean", "diet_low", "diet_high"]
# With predators (PREDATION, or a predator species among the founders): prey eaten, living prey and predators, kills
# per 1000 ticks of predator life; for the prey, share of their life with a predator in view, their speed with and
# without one in view, how much they turn toward it (< 0: away); the same for the predators with a prey in view
PREDATION_HEADER = ["deaths_eaten", "prey", "predators", "kill_rate", "prey_threat_frac", "prey_speed_threat",
                    "prey_speed_calm", "prey_toward", "pred_chase_frac", "pred_speed_chase", "pred_speed_idle",
                    "pred_toward"]


class ContinuousSimulation:
    def __init__(self, rng, timeline_path=None, founders=None, verbose=False, start_tick=0, append=False,
                 log_deaths=False, cfg=config):
        """`founders`: {profile: [(genome, size) or (genome, size, diet)]} to start from a saved population
        (load_population); else random founders of cfg.ACTIVE_PROFILES. `start_tick` and `append`: resume a saved
        run, adding to its timeline.csv."""
        self.cfg = cfg   # Settings in force (see config.Settings); the live module by default
        self.rng = rng
        self.verbose = verbose
        self.timeline_path = timeline_path
        self.world = World(rng, cfg)
        self.world.tick = start_tick
        self.food_level = self.cfg.FOOD_COUNT   # Food per screen now (follows the population, see food_goal)
        self.next_uid = 0
        self.extinct = False
        self.total_births = 0
        self.total_deaths = 0
        # log_deaths=True: one record per death (tick, age, mean speed over its life, children, meals, cause)
        self.death_log = [] if log_deaths else None
        self._reset_counters()
        profiles = list(founders) if founders else list(self.cfg.ACTIVE_PROFILES)
        self.species = profiles + ([self.cfg.PREDATOR_PROFILE] if self.cfg.PREDATION and
                                   self.cfg.PREDATOR_PROFILE not in profiles else [])
        self.predation = any(PROFILES[p].get("predator") for p in self.species)   # Predation measures
        self.header = SAMPLE_HEADER + [f"pop__{p}" for p in self.species]
        self.diets = self.cfg.FOOD_TYPES > 1   # Diet gene in play (several kinds of food)
        if self.diets:
            self.header += DIET_HEADER + [f"diet__{p}" for p in self.species]
            if self.cfg.FOOD_TYPES > 2:
                self.header += [f"diet_kind{k}" for k in range(self.cfg.FOOD_TYPES)]
        if self.predation:
            self.header += PREDATION_HEADER
        for index, name in enumerate(profiles):
            if founders:
                for genome, size, *diet in founders[name]:
                    brain = new_brain(name)
                    brain.set_genome(genome)
                    extra = {"diet": diet[0] if diet else self._founder_diet()} if self.diets else {}
                    self._add(brain, name, size=size if self.cfg.SIZE_MODE != "fixe" else 1.0, **extra)
            else:
                for _ in range(_share(self.cfg.INITIAL_POPULATION, index, len(profiles))):
                    brain = new_brain(name)
                    brain.randomize(rng, self.cfg.NN_INIT_STD)
                    self._add(brain, name, **({"diet": self._founder_diet()} if self.diets else {}))
        if timeline_path and append and os.path.exists(timeline_path):
            self.header = _upgrade_header(timeline_path, self.header)
        elif timeline_path:
            os.makedirs(os.path.dirname(timeline_path) or ".", exist_ok=True)
            with open(timeline_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(self.header)

    # ---------- one tick ----------

    def step(self):
        """One tick: the world moves, then old age, births, and removal of the dead. Returns False once extinct."""
        if self.extinct:
            return False
        world = self.world
        if world.tick % FOOD_UPDATE_TICKS == 0:
            self.update_food(FOOD_UPDATE_TICKS)
        if self.cfg.PREDATION and world.tick == self.cfg.PREDATOR_START:
            self.introduce_predators()
        world.update()
        s, cs = world.store, world.creatures
        alive = s.col("alive")
        self.life_ticks += int(alive.sum())
        if self.predation:
            self.hunter_ticks += int((alive & IS_PREDATOR[s.col("species")]).sum())
        if self.cfg.AGE_MAX:
            for i in np.nonzero(alive & (s.col("age") >= self.cfg.AGE_MAX))[0].tolist():
                cs[i].alive = False
                cs[i].death_cause = "vieillesse"
        # Births: energy and age tested on the columns, the cooldown (rarely set) on the few creatures that pass
        ready = s.col("alive") & (s.col("energy") >= self.cfg.REPRO_THRESHOLD * s.col("body")) & \
            (s.col("age") >= self.cfg.MATURITY_AGE)
        for parent in [cs[i] for i in np.nonzero(ready)[0].tolist() if self._can_give_birth(cs[i])]:
            if len(world.creatures) >= self.pop_max:
                self.cap_blocked += 1
                continue
            self._give_birth(parent)
        dead = np.nonzero(~s.col("alive"))[0].tolist()
        for c in [world.creatures[i] for i in dead]:
            if not c.alive:
                self.deaths[c.death_cause or "faim"] += 1
                self.death_ages.append(c.age)
                self.total_deaths += 1
                if self.death_log is not None:
                    self.death_log.append({"tick": world.tick, "age": c.age, "profile": c.profile,
                                           "mean_speed": c.speed_sum / c.age if c.age else 0.0,
                                           "children": c.children, "food": c.food_eaten,
                                           "lineage_gen": c.lineage_gen, "cause": c.death_cause})
        if dead:
            world.creatures = [world.creatures[i] for i in np.nonzero(s.col("alive"))[0].tolist()]
        if world.tick % self.cfg.SAMPLE_TICKS == 0:
            self._sample()
        if not world.creatures:
            self.extinct = True
            if self.world.tick % self.cfg.SAMPLE_TICKS:
                self._sample()   # Last line: the extinction itself
        return not self.extinct

    def food_goal(self):
        """Food per screen that the population calls for right now: FOOD_COUNT with no creature, FOOD_COUNT_MIN from
        FOOD_PRESSURE_POP living creatures born in this world on, a straight line in between. Big, thriving
        population → scarce food; collapse → food comes back."""
        hi, lo = self.cfg.FOOD_COUNT, self.cfg.FOOD_COUNT_MIN
        # Only creatures born in this world count: the founders (random, or loaded) mostly die in the first bottleneck,
        # the food must not get scarce because of them
        born = sum(1 for c in self.world.creatures if c.lineage_gen > 0 and not c._spec.get("predator"))
        pressure = min(1.0, born / max(1, self.cfg.FOOD_PRESSURE_POP))
        return hi + (lo - hi) * pressure

    def food_per_screen(self):
        """Current food per screen: follows food_goal() with a delay of about FOOD_ADAPT_TICKS (smoothed)."""
        return self.food_level

    def update_food(self, ticks=None):
        """Moves the food level toward food_goal() (`ticks` since the last update; None = jump to the goal) and
        adjusts the number of food sources. Called every FOOD_UPDATE_TICKS, and when a setting changes."""
        goal = self.food_goal()
        if ticks is None or self.cfg.FOOD_ADAPT_TICKS <= 0:
            self.food_level = goal
        else:
            self.food_level += (goal - self.food_level) * min(1.0, ticks / self.cfg.FOOD_ADAPT_TICKS)
        if self.world._count(self.food_level) != len(self.world.foods):
            self.world.resize_items(self.food_level)

    @property
    def pop_max(self):
        """Computing cap of the whole world: POP_MAX per screen, like food and obstacles."""
        return self.cfg.POP_CAP

    @property
    def new_sample(self):
        """True on the tick a line was just added to timeline.csv."""
        return self.world.tick % self.cfg.SAMPLE_TICKS == 0 or self.extinct

    def descendant_of(self, creature):
        """A living descendant of `creature` (youngest child first, then grandchildren...), or None."""
        family, frontier = {creature.uid}, {creature.uid}
        while frontier:
            kids = [c for c in self.world.creatures if c.parent_id in frontier and c.uid not in family]
            alive = [c for c in kids if c.alive]
            if alive:
                return max(alive, key=lambda c: c.birth_tick)
            frontier = {c.uid for c in kids}
            family |= frontier
        return None

    def run(self, ticks):
        """Runs up to `ticks` ticks, or until extinction. Returns the number of ticks played."""
        start = self.world.tick
        while self.world.tick - start < ticks and self.step():
            pass
        return self.world.tick - start

    # ---------- births ----------

    def _can_give_birth(self, c):
        # Threshold, cost and energy of the newborn scale with the body: a small creature has a small reserve
        return (c.energy >= self.cfg.REPRO_THRESHOLD * c.body and c.age >= self.cfg.MATURITY_AGE
                and (c.last_birth_age is None or c.age - c.last_birth_age >= self.cfg.REPRO_COOLDOWN))

    def _give_birth(self, parent):
        parent.energy -= self.cfg.REPRO_COST * parent.body
        parent.last_birth_age = parent.age
        parent.children += 1
        brain = new_brain(parent.profile)
        brain.set_genome(mutate(parent.brain.get_genome(), self.rng, self.cfg.MUTATION_STD))
        child = self._add(brain, parent.profile, energy=self.cfg.REPRO_CHILD_ENERGY * parent.body,
                          near=(parent.x, parent.y), parent_id=parent.uid, lineage_gen=parent.lineage_gen + 1,
                          size=self._child_size(parent.size), **self._child_diet(parent.diet))
        child.energy = min(child.energy, child.energy_max)
        self.births += 1
        self.total_births += 1

    def _child_size(self, size):
        """Body gene of a newborn: the parent's, times a random factor (mutation), kept in [SIZE_MIN, SIZE_MAX]."""
        if self.cfg.SIZE_MODE == "fixe":
            return 1.0
        size *= math.exp(self.rng.gauss(0.0, self.cfg.SIZE_MUTATION_STD))
        return min(self.cfg.SIZE_MAX, max(self.cfg.SIZE_MIN, size))

    def _founder_diet(self):
        """Diet of a founder without one (DIET_FOUNDERS): specialists of each food in turn, or drawn at random."""
        if self.cfg.DIET_FOUNDERS == "hasard":
            return self.rng.random()
        self._founders_made = getattr(self, "_founders_made", 0) + 1
        kinds = self.cfg.FOOD_TYPES
        return float(kind_position(self._founders_made % kinds, kinds))

    def _child_diet(self, diet):
        """Diet gene of a newborn (several kinds of food): the parent's + N(0, DIET_MUTATION_STD), kept in [0, 1]."""
        if not self.diets:
            return {}
        return {"diet": min(1.0, max(0.0, diet + self.rng.gauss(0.0, self.cfg.DIET_MUTATION_STD)))}

    def introduce_predators(self):
        """PREDATOR_FOUNDERS (per screen) random predators of PREDATOR_PROFILE at random free places (config.PREDATION;
        called at tick PREDATOR_START)."""
        name = self.cfg.PREDATOR_PROFILE
        count = self.world._count(self.cfg.PREDATOR_FOUNDERS)
        source = predator_source(self.cfg)
        if source:   # Evolved predators: genomes and sizes drawn from a saved population
            pool = load_population(source).get(name, [])
            for genome, size, *diet in self.rng.sample(pool, min(count, len(pool))):
                brain = new_brain(name)
                brain.set_genome(genome)
                extra = {"diet": diet[0] if diet else self._founder_diet()} if self.diets else {}
                self._add(brain, name, size=size if self.cfg.SIZE_MODE != "fixe" else 1.0, **extra)
            return
        for _ in range(count):
            brain = new_brain(name)
            brain.randomize(self.rng, self.cfg.NN_INIT_STD)
            self._add(brain, name, **({"diet": self._founder_diet()} if self.diets else {}))

    def _add(self, brain, profile, **kwargs):
        c = self.world.add_creature(brain, profile, uid=self.next_uid, birth_tick=self.world.tick, **kwargs)
        self.next_uid += 1
        return c

    # ---------- measures ----------

    def _reset_counters(self):
        self.births = 0
        self.deaths = {"faim": 0, "vieillesse": 0, "mangé": 0}
        self.death_ages = []
        self.cap_blocked = 0
        self.life_ticks = 0
        self.hunter_ticks = 0   # Ticks of predator life (they eat no food: left out of the food and exploration rates)
        w = getattr(self, "world", None)
        self._blind0 = (w.blind_ticks, w.blind_speed, w.blind_turn) if w is not None else (0, 0.0, 0.0)
        self._eaten0 = getattr(self.world, "eaten", 0)
        self._poisoned0 = getattr(self.world, "poisoned", 0)
        self._predated0 = getattr(self.world, "predated", 0)
        self._hunt0 = {k: dict(v) for k, v in w.hunt.items()} if w is not None else None

    def sample(self):
        """Measures since the last sample (counts) and now (population state)."""
        cs = self.world.creatures
        n = len(cs)
        eaters = self.life_ticks - self.hunter_ticks   # Ticks of life of the creatures that eat food
        per_k = 1000 / eaters if eaters else 0.0
        blind = self.world.blind_ticks - self._blind0[0]   # Exploration counters kept by the world (core/batch.py)
        return {
            "tick": self.world.tick,
            "population": n,
            "births": self.births,
            "deaths_hunger": self.deaths["faim"],
            "deaths_age": self.deaths["vieillesse"],
            "mean_age_at_death": statistics.mean(self.death_ages) if self.death_ages else None,
            "mean_lineage_gen": sum(c.lineage_gen for c in cs) / n if n else None,
            "max_lineage_gen": max((c.lineage_gen for c in cs), default=None),
            # Meals (and poison hits) per 1000 ticks of life: how good the creatures are at feeding, whatever their
            # number
            "food_rate": (self.world.eaten - self._eaten0) * per_k,
            "poison_rate": (self.world.poisoned - self._poisoned0) * per_k,
            "mean_speed": sum(c.speed for c in cs) / n if n else None,
            "mean_energy": sum(c.energy for c in cs) / n if n else None,
            "cap_blocked": self.cap_blocked,
            "food_available": sum(1 for f in self.world.foods if f.cooldown <= 0),
            "food_sources": len(self.world.foods),
            # Body gene (whatever SIZE_MODE: in "neutre" it drifts without effect)
            "mean_size": statistics.mean(c.size for c in cs) if n else None,
            "size_std": statistics.pstdev(c.size for c in cs) if n else None,
            "min_size": min((c.size for c in cs), default=None),
            "max_size": max((c.size for c in cs), default=None),
            # Exploration: share of the life ticks with no available food in view, and the speed and |turn| then.
            # Exploring = moving fast and fairly straight when nothing is in view
            "blind_frac": blind / eaters if eaters else None,
            "blind_speed": (self.world.blind_speed - self._blind0[1]) / blind if blind else None,
            "blind_turn": (self.world.blind_turn - self._blind0[2]) / blind if blind else None,
            **{f"pop__{p}": sum(1 for c in cs if c.profile == p) for p in self.species},
            **(self._diet_sample(cs) if self.diets else {}),
            **(self._predation_sample(cs) if self.predation else {}),
        }

    def _predation_sample(self, cs):
        w = self.world
        h = {k: {m: v - self._hunt0[k][m] for m, v in w.hunt[k].items()} for k in w.hunt}
        hunters = sum(1 for c in cs if c._spec.get("predator"))

        def ratio(a, b):
            return a / b if b else None
        prey, pred = h["predator"], h["prey"]   # What the prey do about predators, the predators about prey
        return {"deaths_eaten": self.deaths["mangé"], "prey": len(cs) - hunters, "predators": hunters,
                "kill_rate": ratio(1000 * (w.predated - self._predated0), self.hunter_ticks),
                "prey_threat_frac": ratio(prey["seen"], prey["ticks"]),
                "prey_speed_threat": ratio(prey["speed_seen"], prey["seen"]),
                "prey_speed_calm": ratio(prey["speed_unseen"], prey["ticks"] - prey["seen"]),
                "prey_toward": ratio(prey["toward"], prey["seen"]),
                "pred_chase_frac": ratio(pred["seen"], pred["ticks"]),
                "pred_speed_chase": ratio(pred["speed_seen"], pred["seen"]),
                "pred_speed_idle": ratio(pred["speed_unseen"], pred["ticks"] - pred["seen"]),
                "pred_toward": ratio(pred["toward"], pred["seen"])}

    def _diet_sample(self, cs):
        diets = [c.diet for c in cs]
        by_species = {f"diet__{p}": [c.diet for c in cs if c.profile == p] for p in self.species}
        return {"diet_mean": statistics.mean(diets) if diets else None,
                "diet_low": sum(d < 0.25 for d in diets) / len(diets) if diets else None,
                "diet_high": sum(d > 0.75 for d in diets) / len(diets) if diets else None,
                **{k: statistics.mean(v) if v else None for k, v in by_species.items()},
                **self._kind_shares(diets)}

    def _kind_shares(self, diets):
        """3 or 4 kinds of food: share of specialists of each kind (diet_kind<k>, DIET_HEADER)."""
        n = self.cfg.FOOD_TYPES
        if n < 3:
            return {}
        near = 0.25 / (n - 1)
        return {f"diet_kind{k}": sum(abs(d - kind_position(k, n)) < near for d in diets) / len(diets) if diets else None
                for k in range(n)}

    def _sample(self):
        s = self.sample()
        self.last_sample = s
        if self.timeline_path:
            with open(self.timeline_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([_cell(s.get(k)) for k in self.header])
        if self.verbose:
            print(f"t {s['tick']:>7} | pop {s['population']:>4} | naiss. {s['births']:>3} | morts faim "
                  f"{s['deaths_hunger']:>3} vieil. {s['deaths_age']:>3} | lignée {_cell(s['mean_lineage_gen'])} | "
                  f"repas/1000t {s['food_rate']:.2f} | plafond {s['cap_blocked']}")
        self._reset_counters()


# ---------- saving a population by hand ----------

def success_key(c):
    """Reproductive success: what natural selection actually rewards. Children first, then meals, then age."""
    return (c.children, c.food_eaten, c.age)


def save_population(sim, path):
    """Saves every living creature: genome per profile, plus lineage depth (for the record) and the tick.
    Restored creatures start fresh (energy, random place): only the genomes carry over."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    data = {"tick": sim.world.tick, "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    for name in {c.profile for c in sim.world.creatures}:
        members = [c for c in sim.world.creatures if c.profile == name]
        data[f"genomes__{name}"] = np.array([c.brain.get_genome() for c in members])
        data[f"lineage__{name}"] = np.array([c.lineage_gen for c in members])
        data[f"sizes__{name}"] = np.array([c.size for c in members])
        if getattr(sim, "diets", False):   # Diet gene in play only with two kinds of food
            data[f"diets__{name}"] = np.array([c.diet for c in members])
    tmp = path[:-4] + "_tmp.npz" if path.endswith(".npz") else path + "_tmp.npz"
    np.savez(tmp, **data)
    os.replace(tmp, path if path.endswith(".npz") else path + ".npz")


def predator_source(cfg):
    """The population file the predators of this seed come from (cfg.PREDATOR_POPULATION), or "" (random ones).
    A list: seed s takes the path (s - 1) mod len, one lineage per seed."""
    source = cfg.PREDATOR_POPULATION
    if isinstance(source, (list, tuple)):
        return source[(cfg.SEED - 1) % len(source)] if source else ""
    return source or ""


def load_population(path, with_tick=False):
    """{profile: [(genome, size)]} from save_population (size 1 for saves made before the size gene); (genome, size,
    diet) for a population saved with two kinds of food.
    with_tick=True: (founders, tick of the save).
    Profiles that no longer exist, or whose network changed size, are left out (message printed)."""
    from brain.profiles import PROFILES, n_params
    founders = {}
    with np.load(path) as data:
        for key in data.files:
            if not key.startswith("genomes__"):
                continue
            name, genomes = key.split("__", 1)[1], data[key]
            if name not in PROFILES or genomes.ndim != 2 or genomes.shape[1] != n_params(name):
                print(f"{os.path.basename(path)} : espèce {name} ignorée (inconnue ou réseau modifié)")
                continue
            sizes = data[f"sizes__{name}"] if f"sizes__{name}" in data.files else np.ones(len(genomes))
            if f"diets__{name}" in data.files:   # (genome, size, diet); saves before the diet gene: (genome, size)
                founders[name] = [(g, float(sz), float(d)) for g, sz, d in zip(genomes, sizes, data[f"diets__{name}"])]
            else:
                founders[name] = [(g, float(sz)) for g, sz in zip(genomes, sizes)]
        tick = int(data["tick"]) if "tick" in data.files else 0
    return (founders, tick) if with_tick else founders


def read_population(path, with_tick=False):
    """load_population for the game: None (message printed) if the file is unreadable (corrupt, truncated, not a
    population), so a bad save never stops the game."""
    try:
        return load_population(path, with_tick)
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile) as err:
        print(f"{os.path.basename(path)} : fichier de population illisible ({err})")
        return None


def populations_dir(cfg=config):
    return os.path.join(cfg.SAVE_DIR, "populations")


def snapshot_path(label, cfg=config):
    """saves/populations/<date>_<label>.npz: where the game keeps the populations saved by hand."""
    return os.path.join(populations_dir(cfg), time.strftime("%Y%m%d_%H%M%S") + f"_{label}.npz")


def autosave_path(cfg=config):
    """Population written when the game quits, reloaded at the next launch (config.LOAD_ON_START)."""
    return os.path.join(cfg.SAVE_DIR, "autosave.npz")


def latest_snapshot(cfg=config):
    """Most recent population saved by hand, or None."""
    folder = populations_dir(cfg)
    if not os.path.isdir(folder):
        return None
    files = sorted(f for f in os.listdir(folder) if f.endswith(".npz"))
    return os.path.join(folder, files[-1]) if files else None


def _upgrade_header(path, header):
    """A resumed run whose timeline.csv has other columns (older version, other species): rewritten with the new
    columns, empty cells where the old rows had no value."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        old = next(reader, None)
        rows = list(reader)
    if old == header:
        return header
    columns = header + [c for c in (old or []) if c not in header]
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        for row in rows:
            values = dict(zip(old or [], row))
            writer.writerow([values.get(c, "") for c in columns])
    os.replace(tmp, path)
    return columns


def _share(total, index, n):
    base, rest = divmod(total, max(1, n))
    return base + (1 if index < rest else 0)


def _cell(v):
    if v is None:
        return ""
    return round(v, 3) if isinstance(v, float) else v
