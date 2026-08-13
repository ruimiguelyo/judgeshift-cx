export type Choice = 'A' | 'B'
export type Language = 'en' | 'pt-PT'

export interface StrategySummary {
  strategy: string
  label: string
  n_total: number
  n_answered: number
  coverage: number
  agreement: number | null
  agreement_ci95: [number, number] | null
  end_to_end_accuracy: number | null
  cohen_kappa: number | null
  order_pairs: number | null
  order_agreement: number | null
  order_flip_rate: number | null
  mean_confidence: number | null
  parser_repairs: number
  model_outputs: number
}

export interface Breakdown {
  strategy: string
  dimension: string
  slice: string
  n: number
  answered: number
  coverage: number
  agreement: number | null
  agreement_ci95: [number, number] | null
}

export interface LanguageConsistency {
  strategy: string
  n_groups: number
  comparable_groups: number
  consistency: number | null
}

export interface SourceMetadata {
  dataset: string
  url: string
  license: string
  row: number | null
  annotator_votes: number[]
  transformation: string | null
}

export interface Prediction {
  choice: Choice | null
  correct: boolean | null
  abstained: boolean
  confidence: number | null
  swapped_choice: Choice | null
  order_stable: boolean | null
  rationale: string
}

export interface EvalCase {
  id: string
  group_id: string
  language: Language
  source_kind: 'human_preference' | 'human_preference_transferred' | 'policy_reference'
  prompt: string
  response_a: string
  response_b: string
  preferred: Choice
  primary_dimension: string
  risk: 'low' | 'medium' | 'high'
  reference_rationale: string
  source: SourceMetadata | null
  predictions: Record<string, Prediction>
}

export interface Results {
  schema_version: string
  metadata: {
    generated_at: string
    dataset_sha256: string
    git_revision: string | null
    model: string | null
    model_revision: string | null
    generation: {
      temperature: number
      batch_size: number
      local_only: boolean
    }
    environment: {
      python: string
      torch: string | null
      cuda_available: boolean
      cuda: string | null
      gpu: string | null
    }
  }
  dataset: {
    cases: number
    paired_scenarios: number
    languages: Language[]
    source_counts: Record<string, number>
  }
  strategies: StrategySummary[]
  language_consistency: LanguageConsistency[]
  breakdowns: Breakdown[]
  cases: EvalCase[]
}
