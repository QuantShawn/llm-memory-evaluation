import unittest

from memory_benchmark.simulation import ExperimentConfig, Variant, aggregate, evaluate_variant, generate_trial


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.config = ExperimentConfig(seeds=(7, 13), sequence_length=36, facts=4, scopes=2, sessions=2, memory_capacity=6)

    def test_workload_is_reproducible_by_seed(self):
        self.assertEqual(generate_trial(self.config, 7), generate_trial(self.config, 7))
        self.assertNotEqual(generate_trial(self.config, 7), generate_trial(self.config, 13))

    def test_metrics_are_bounded_and_resources_nonnegative(self):
        result = evaluate_variant(self.config, Variant("explicit", "governed", "durable"), 7)
        for metric in ("accuracy", "stale_rate", "contamination_rate", "retention_0_5", "retention_6_20", "retention_21_plus", "provenance_coverage"):
            self.assertGreaterEqual(result[metric], 0.0)
            self.assertLessEqual(result[metric], 1.0)
        self.assertGreaterEqual(result["storage"], 0.0)
        self.assertGreaterEqual(result["retrieval_work"], 0.0)

    def test_governance_ablation_reduces_noise_contamination(self):
        governed = aggregate(self.config, [Variant("explicit", "governed", "durable")])
        append = aggregate(self.config, [Variant("explicit", "governed_no_verification", "durable")])
        self.assertLessEqual(governed["explicit/governed/durable"]["contamination_rate"][0],
                             append["explicit/governed_no_verification/durable"]["contamination_rate"][0])
        no_supersession = aggregate(self.config, [Variant("explicit", "governed_no_supersession", "durable")])
        self.assertGreater(no_supersession["explicit/governed_no_supersession/durable"]["retrieval_work"][0],
                           governed["explicit/governed/durable"]["retrieval_work"][0])
