from .core.template import MAX_STRENGTH, SetScheme, Template
from .exercise_set import ExerciseSet, optimize_warmup_weight
from .formatting import Formatter, PlainFormatter

# ---------------------------------------------------------------------------
# EXERCISE CLUSTER CLASS
# ---------------------------------------------------------------------------


class ExerciseCluster:
    SQUAT = "squat"
    BENCHPRESS = "bench press"
    DEADLIFT = "deadlift"
    ZERCHER_DEADLIFT = "zercher deadlift"
    TRAP_BAR_DEADLIFT = "trap bar deadlift"
    RDL = "rdl"
    WPU = "weighted pullup"
    OHP = "overhead press"
    FRONT_SQUAT = "front squat"
    ZERCHER_SQUAT = "zercher squat"

    def __init__(
        self,
        week=1,
        exercise="",
        oneRepMax: float = 0,
        body_weight=None,
        bar_weight=45.0,
        bar_label: str | None = None,
        formatter: Formatter | None = None,
        template: Template = MAX_STRENGTH,
    ):
        self.template = template
        self.week = week
        self.exercise = exercise
        self.oneRepMax = oneRepMax
        self.body_weight = body_weight
        self.bar_weight = bar_weight
        self.bar_label = bar_label
        self.sets: list[ExerciseSet] = []
        self.formatter = formatter or PlainFormatter()
        self.calc_sets()

    def __str__(self):
        return self.render()

    def render(self, formatter: Formatter | None = None) -> str:
        fmt = formatter or self.formatter or PlainFormatter()
        out = []
        last = len(self.sets) - 1

        for i, s in enumerate(self.sets):
            info = s.describe()
            line = f"{info['set_rep']} - {info['weight_label']}"
            if info["plate_breakdown"]:
                line += f" - {info['plate_breakdown']}"

            if i == last:
                line = fmt.bold(line)

            out.append(fmt.list_item(line))

        return "\n".join(out)

    def __getitem__(self, item):
        return self.sets[item]

    # ------------------------- PROPERTIES -------------------------

    @property
    def week(self):
        return self.__week

    @week.setter
    def week(self, w):
        w = int(w)
        if w not in self.template.weeks:
            w = 1
        self.__week = w
        self.week_multiplier = self.template.week_multiplier(w)

    @property
    def week_multiplier(self):
        return self.__week_multiplier

    @week_multiplier.setter
    def week_multiplier(self, m: float):
        self.__week_multiplier = m
        # keep label behavior compatible with older code/tests
        self.label = m

    @property
    def label(self) -> str:
        return self.__label

    @label.setter
    def label(self, _m):
        # derive label text from current multiplier
        self.__label = f"{int(self.week_multiplier * 100)}%"

    @property
    def working_weight(self):
        return ExerciseSet.round_weight(self.oneRepMax * self.week_multiplier)

    def add(self, set_obj: ExerciseSet):
        self.sets.append(set_obj)

    # ------------------------- MAIN LOGIC -------------------------

    def calc_sets(self):
        rule = self.template.rule(self.exercise)
        if rule is None:
            self.sets = []
            return

        schemes = self.template.set_schemes(self.exercise, self.week)
        built_sets = [self._build_set(scheme, rule.kind) for scheme in schemes]

        # Warm-ups: reduce plate clutter and only add plates toward the next set
        if rule.kind == "barbell":
            for idx, (scheme, s) in enumerate(zip(schemes, built_sets)):
                if scheme.multiplier < 1.0:
                    next_weight = built_sets[idx + 1].weight if idx + 1 < len(built_sets) else None
                    s.weight = optimize_warmup_weight(
                        total_weight=s.weight,
                        bar_weight=self.bar_weight,
                        threshold=2.5,
                        next_total_weight=next_weight,
                    )

        self.sets = built_sets

    def _build_set(self, scheme: SetScheme, kind: str) -> ExerciseSet:
        s = ExerciseSet(
            min_set=scheme.min_sets,
            max_set=scheme.max_sets,
            min_reps=scheme.min_reps,
            max_reps=scheme.max_reps,
            bar_weight=self.bar_weight,
            bar_label=self.bar_label,
            formatter=self.formatter,
        )
        if kind == "barbell":
            s.calc_lifting_weight(self.working_weight, scheme.multiplier)
        elif kind == "wpu":
            s.bar = False
            s.calc_weighted_pullup(self.oneRepMax, self.body_weight, scheme.multiplier * self.week_multiplier)
            s.plate_breakdown_on = s.weight > 0
        return s
