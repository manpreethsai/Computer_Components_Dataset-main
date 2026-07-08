# Agent Run Report

## Architecture Overview

The PC configuration agent uses a LangGraph loop:
gather requirements -> plan -> select components (tool-backed dataset search)
-> validate (deterministic rules) -> self-critique -> present JSON response.

LLM handles language understanding, planning, critique, and rationales.
Python handles CSV search, compatibility validation, and budget math.

```mermaid
flowchart TD
  message[--message] --> gather[GatherRequirements]
  gather --> plan[PlanBuild]
  plan --> select[SelectComponents]
  select --> validate[ValidateBuild]
  validate --> critique[SelfCritique]
  critique --> json[JSON_Output]
  feedback[--feedback] --> gather
```

## Design Trade-offs

- Hybrid selection: LLM plans, Python picks from filtered CSV rows (prevents hallucinated parts).
- Socket inference heuristics compensate for missing CPU socket column in dataset.
- Mock LLM mode enables CI evaluation without API keys.

## Latest Agent Trace

This trace belongs to the most recent `--message` run.

**Input (`--message`):** `Gaming PC for 1080p with a $1000 budget.`

**Feedback (`--feedback`):** none

**Result:** feasible=True, total_price=674.36

**Summary:** Build looks acceptable for mock mode.

```json
{
  "session_id": "ce34d5bd",
  "started_at": "2026-07-08T13:25:21.197687+00:00",
  "steps": [
    {
      "step": "gather",
      "requirements": {
        "use_case": "gaming",
        "budget_usd": 1000.0,
        "target_resolution": null,
        "min_ram_gb": 8,
        "min_storage_gb": 1000,
        "platform": "intel",
        "gpu_brand": "nvidia",
        "needs_discrete_gpu": true,
        "preferences": [],
        "constraints": [],
        "confidence": 0.9,
        "clarifications_needed": []
      }
    },
    {
      "step": "plan",
      "plan": {
        "categories": [
          "cpu",
          "motherboard",
          "memory",
          "storage",
          "video_card",
          "power_supply",
          "case",
          "cpu_cooler",
          "os"
        ],
        "budget_allocations": {},
        "platform": "any",
        "needs_gpu": true,
        "notes": "mock plan"
      }
    },
    {
      "step": "select",
      "tool": "search_components",
      "categories": [
        "cpu",
        "motherboard",
        "memory",
        "storage",
        "video_card",
        "power_supply",
        "case",
        "cpu_cooler",
        "os"
      ]
    },
    {
      "step": "validate",
      "issues": [],
      "iteration": 1
    },
    {
      "step": "critique",
      "critique": {
        "approved": true,
        "issues": [],
        "suggestions": [],
        "summary": "Build looks acceptable for mock mode."
      }
    },
    {
      "step": "present",
      "response": {
        "components": [
          {
            "category": "cpu",
            "name": "Intel Celeron 440",
            "price": 49.99,
            "rationale": "Selected cpu from dataset based on requirements and budget.",
            "raw": {
              "name": "Intel Celeron 440",
              "price": 49.99,
              "core_count": 1,
              "core_clock": 2.0,
              "boost_clock": NaN,
              "microarchitecture": "Core",
              "tdp": 35,
              "graphics": NaN,
              "_price": 49.99
            }
          },
          {
            "category": "motherboard",
            "name": "ASRock H81 Pro BTC",
            "price": 44.98,
            "rationale": "Selected motherboard from dataset based on requirements and budget.",
            "raw": {
              "name": "ASRock H81 Pro BTC",
              "price": 44.98,
              "socket": "LGA1150",
              "form_factor": "ATX",
              "max_memory": 16,
              "memory_slots": 2,
              "color": "Black / Silver",
              "_price": 44.98
            }
          },
          {
            "category": "memory",
            "name": "Timetec 75TT133U2R8-8G 8 GB",
            "price": 11.99,
            "rationale": "Selected memory from dataset based on requirements and budget.",
            "raw": {
              "name": "Timetec 75TT133U2R8-8G 8 GB",
              "price": 11.99,
              "speed": "3,1333",
              "modules": "1,8",
              "price_per_gb": 1.499,
              "color": "Green / Black",
              "first_word_latency": 13.503,
              "cas_latency": 9.0,
              "_price": 11.99,
              "ram_sticks": 1,
              "ram_gb_per_stick": 8,
              "ram_total_gb": 8
            }
          },
          {
            "category": "storage",
            "name": "Samsung Spinpoint M8",
            "price": 29.49,
            "rationale": "Selected storage from dataset based on requirements and budget.",
            "raw": {
              "name": "Samsung Spinpoint M8",
              "price": 29.49,
              "capacity": 1000.0,
              "price_per_gb": 0.029,
              "type": "5400",
              "cache": 8.0,
              "form_factor": "2.5",
              "interface": "SATA 3.0 Gb/s",
              "_price": 29.49,
              "capacity_gb": 1000
            }
          },
          {
            "category": "video_card",
            "name": "MSI GeForce RTX 2060 VENTUS GP OC",
            "price": 349.99,
            "rationale": "Selected video_card from dataset based on requirements and budget.",
            "raw": {
              "name": "MSI GeForce RTX 2060 VENTUS GP OC",
              "price": 349.99,
              "chipset": "GeForce RTX 2060",
              "memory": 6.0,
              "core_clock": 1365.0,
              "boost_clock": 1710.0,
              "color": "Gray / Black",
              "length": 231.0,
              "_price": 349.99
            }
          },
          {
            "category": "power_supply",
            "name": "CoolMax V-400",
            "price": 24.99,
            "rationale": "Selected power_supply from dataset based on requirements and budget.",
            "raw": {
              "name": "CoolMax V-400",
              "price": 24.99,
              "type": "ATX",
              "efficiency": NaN,
              "wattage": 400,
              "modular": "false",
              "color": NaN,
              "_price": 24.99
            }
          },
          {
            "category": "case",
            "name": "Zalman T8",
            "price": 42.95,
            "rationale": "Selected case from dataset based on requirements and budget.",
            "raw": {
              "name": "Zalman T8",
              "price": 42.95,
              "type": "ATX Mid Tower",
              "color": "Black",
              "psu": NaN,
              "side_panel": NaN,
              "external_volume": 33.4,
              "internal_35_bays": 2,
              "_price": 42.95
            }
          },
          {
            "category": "cpu_cooler",
            "name": "Iceberg Thermal IceFLOE T95",
            "price": 9.99,
            "rationale": "Selected cpu_cooler from dataset based on requirements and budget.",
            "raw": {
              "name": "Iceberg Thermal IceFLOE T95",
              "price": 9.99,
              "rpm": "1000,2200",
              "noise_level": "32.3",
              "color": "Teal / Silver",
              "size": NaN,
              "_price": 9.99
            }
          },
          {
            "category": "os",
            "name": "Microsoft Windows 11 Home OEM - DVD 64-bit",
            "price": 109.99,
            "rationale": "Selected os from dataset based on requirements and budget.",
            "raw": {
              "name": "Microsoft Windows 11 Home OEM - DVD 64-bit",
              "price": 109.99,
              "mode": "64",
              "max_memory": 128,
              "_price": 109.99
            }
          }
        ],
        "total_price": 674.36,
        "summary": "Build looks acceptable for mock mode.",
        "feasible": true,
        "clarifications": [],
        "validation_issues": []
      }
    }
  ]
}
```
