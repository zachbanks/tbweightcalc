from exercise_cluster import ExerciseCluster
from exercise_set import ExerciseSet

class Calc:

    # Return cluster of squat sets.
    @classmethod
    def squat_progression(cls, weight):
        multiplier = [0.4, 0.6, 0.8, 1.0]
        cluster = ExerciseCluster(exercise = 'squat')
        # 2x5 - Bar
        cluster.add(ExerciseSet(min_set=2, max_reps=5, weight=ExerciseCluster.bar_weight))

        # 1x5
