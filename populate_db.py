import json
import os

DB_FILE = "database.json"

WHO_NEW_PARAMS = [
    ("Acrylamide", "mg/L", 0.0005, "Probable human carcinogen. Derived from polyacrylamide coagulants.", "Strict control of coagulant dosage. Maximize polymer efficiency."),
    ("Alachlor", "mg/L", 0.02, "Toxic pesticide. Probable human carcinogen.", "Granular activated carbon (GAC) or ozone oxidation."),
    ("Aldicarb", "mg/L", 0.01, "Highly toxic carbamate pesticide. Severe neurotoxic effects (cholinesterase inhibitor).", "Activated carbon adsorption. Avoid agricultural runoff."),
    ("Aldrin / Dieldrin", "ug/L", 0.03, "Persistent organic pollutants (POPs). Bioaccumulative neurotoxin.", "Activated carbon or reverse osmosis (RO)."),
    ("Aluminium (Al)", "mg/L", 0.9, "Neurotoxicity at very high levels. Indicator of poor coagulation control.", "Optimize flocculation and filtration. Adjust pH during coagulation."),
    ("Antimony (Sb)", "mg/L", 0.02, "Toxic heavy metal. Causes gastrointestinal and cardiac issues.", "Coagulation, reverse osmosis, or activated alumina."),
    ("Atrazine", "mg/L", 0.1, "Herbicide. Probable endocrine disruptor and reproductive toxicant.", "Activated carbon filtration or advanced oxidation."),
    ("Benzene", "mg/L", 0.01, "Known human carcinogen. Causes leukemia.", "Air stripping, activated carbon, or advanced oxidation (AOP)."),
    ("Benzo[a]pyrene", "ug/L", 0.7, "Polycyclic aromatic hydrocarbon (PAH). Known highly potent carcinogen.", "Precipitation, GAC, or advanced filtration."),
    ("Bromate", "mg/L", 0.01, "Probable human carcinogen. Disinfection by-product of ozonation.", "Control ozone dosage. Use ammonia addition to form bromamines."),
    ("Bromodichloromethane", "mg/L", 0.06, "Disinfection by-product (THM). Possible human carcinogen.", "Reduce natural organic matter (NOM) before chlorination."),
    ("Bromoform", "mg/L", 0.1, "Disinfection by-product (THM). Possible carcinogen.", "Pre-treatment to remove organics. Optimize chlorination."),
    ("Carbofuran", "mg/L", 0.007, "Highly toxic carbamate insecticide. Neurotoxic effects.", "GAC adsorption. Prevent agricultural runoff."),
    ("Carbon Tetrachloride", "ug/L", 4.0, "Volatile organic compound (VOC). Liver and kidney toxicant; possible carcinogen.", "Air stripping or activated carbon."),
    ("Chlorate", "mg/L", 0.7, "Disinfection by-product of chlorine dioxide. High doses affect thyroid and red blood cells.", "Limit chlorine dioxide use. Use fresh hypochlorite solutions."),
    ("Chlordane", "ug/L", 0.2, "Persistent organochlorine pesticide. Liver damage and probable carcinogen.", "Activated carbon adsorption."),
    ("Chlorite", "mg/L", 0.7, "Disinfection by-product. Causes oxidative stress and affects red blood cells.", "Control chlorine dioxide dosing. Use ferrous iron reduction."),
    ("Chloroform", "mg/L", 0.3, "Trihalomethane (DBP). Probable human carcinogen. Central nervous system effects.", "Reduce organic precursors prior to adding chlorine. Enhanced coagulation."),
    ("Chlorpyrifos", "mg/L", 0.03, "Organophosphate insecticide. Neurotoxic (cholinesterase inhibitor).", "Activated carbon or ozone treatment."),
    ("Microcystin-LR", "ug/L", 1.0, "Algal toxin (cyanotoxin). Highly potent liver toxin and tumor promoter.", "Powdered activated carbon (PAC), ozone, or advanced filtration. Do NOT boil."),
    ("2,4-D", "mg/L", 0.03, "Phenoxy herbicide. Liver and kidney toxicity.", "GAC adsorption."),
    ("DDT", "ug/L", 1.0, "Banned persistent organic pollutant. Accumulates in fatty tissue, disrupting endocrine systems.", "Activated carbon adsorption. Long-term watershed protection."),
    ("Di(2-ethylhexyl)phthalate", "ug/L", 8.0, "Plasticizer (DEHP). Endocrine disruptor affecting reproduction.", "GAC or reverse osmosis."),
    ("Dibromoacetonitrile", "mg/L", 0.07, "Disinfection by-product. Mutagenic properties.", "Enhanced coagulation to remove organic nitrogen precursors."),
    ("Dibromochloromethane", "mg/L", 0.1, "Trihalomethane (DBP). Liver and kidney toxicity.", "Remove organic precursors before disinfection."),
    ("1,2-Dibromo-3-chloropropane", "ug/L", 1.0, "Nematocide (DBCP). Known male reproductive toxicant and carcinogen.", "Air stripping and GAC filtration."),
    ("1,2-Dibromoethane", "ug/L", 0.4, "Soil fumigant (EDB). Highly toxic carcinogen.", "Air stripping followed by vapor-phase carbon adsorption."),
    ("Dichloroacetate", "mg/L", 0.05, "Disinfection by-product (HAA). Liver carcinogen in animals.", "Reduce organic matter before chlorination."),
    ("Dichloroacetonitrile", "mg/L", 0.02, "Nitrogenous disinfection by-product. Toxic and mutagenic.", "Optimize coagulation. Avoid pre-chlorination of nitrogen-rich water."),
    ("1,2-Dichlorobenzene", "mg/L", 1.0, "Industrial solvent. Liver, kidney, and blood toxicity.", "Air stripping or GAC."),
    ("1,4-Dichlorobenzene", "mg/L", 0.3, "Moth repellent / deodorizer. Possible carcinogen.", "Activated carbon or air stripping."),
    ("1,2-Dichloroethane", "mg/L", 0.03, "Industrial chemical. Probable human carcinogen.", "Air stripping or GAC."),
    ("1,1-Dichloroethene", "mg/L", 0.03, "Plastic manufacturing chemical. Liver/kidney damage.", "Air stripping or GAC."),
    ("1,2-Dichloroethene", "mg/L", 0.05, "Solvent. Central nervous system depressant; liver toxicant.", "Air stripping or GAC."),
    ("Dichloromethane", "mg/L", 0.02, "Solvent. Probable human carcinogen; causes carbon monoxide toxicity in the body.", "Air stripping or advanced oxidation."),
    ("1,2-Dichloropropane", "mg/L", 0.04, "Pesticide and solvent. Liver and kidney damage.", "Air stripping or GAC."),
    ("1,3-Dichloropropene", "mg/L", 0.02, "Soil fumigant. Respiratory and skin irritant; possible carcinogen.", "GAC adsorption."),
    ("Dichlorprop", "mg/L", 0.1, "Herbicide. Liver and kidney toxicity at high doses.", "GAC filtration."),
    ("Dimethoate", "mg/L", 0.006, "Organophosphate insecticide. Neurotoxic.", "Ozone or GAC treatment."),
    ("1,4-Dioxane", "mg/L", 0.05, "Industrial stabilizer. Probable human carcinogen.", "Advanced oxidation processes (AOPs). Extremely recalcitrant to standard filtration."),
    ("Endrin", "ug/L", 0.6, "Persistent pesticide. Highly toxic neurotoxin causing convulsions.", "Activated carbon adsorption."),
    ("Epichlorohydrin", "ug/L", 0.4, "Industrial chemical. Carcinogen and respiratory irritant.", "Control limits on coagulant polymer impurities."),
    ("Ethylbenzene", "mg/L", 0.3, "Petrochemical. Liver/kidney damage and inner ear toxicity.", "Air stripping or GAC."),
    ("Fenoprop", "mg/L", 0.009, "Herbicide (Silvex). Liver and kidney damage.", "GAC filtration."),
    ("Formaldehyde", "mg/L", 0.9, "Disinfection by-product of ozonation. Known carcinogen.", "Biological filtration (biofilters) after ozonation."),
    ("Lindane", "ug/L", 2.0, "Pesticide. Liver and kidney damage, neurological toxicant.", "GAC adsorption."),
    ("MCPA", "ug/L", 2.0, "Herbicide. Liver and kidney toxicity.", "GAC filtration or ozone."),
    ("Methoxychlor", "mg/L", 0.02, "Pesticide. Endocrine disruptor.", "GAC adsorption."),
    ("Metolachlor", "mg/L", 0.01, "Herbicide. Possible human carcinogen.", "GAC or AOP."),
    ("Molinate", "mg/L", 0.006, "Herbicide. Reproductive toxicity (sperm motility).", "GAC adsorption."),
    ("NDMA", "ug/L", 0.1, "N-Nitrosodimethylamine. Extremely potent carcinogen formed during chloramination.", "UV irradiation (high dose) or control chloramine application."),
    ("Pentachlorophenol", "mg/L", 0.009, "Wood preservative. Highly toxic neurotoxin and probable carcinogen.", "GAC adsorption or AOP."),
    ("Permethrin", "mg/L", 0.3, "Pyrethroid insecticide. Neurological effects at very high doses.", "GAC filtration."),
    ("Simazine", "ug/L", 2.0, "Herbicide. Probable human carcinogen; causes weight loss and blood effects.", "GAC adsorption."),
    ("Styrene", "mg/L", 0.02, "Plastic compound. Liver/kidney damage and possible carcinogen.", "Air stripping or GAC."),
    ("2,4,5-T", "mg/L", 0.009, "Herbicide. Liver and kidney damage.", "GAC adsorption."),
    ("Terbuthylazine", "mg/L", 0.007, "Herbicide. Reduced body weight and organ damage.", "GAC adsorption."),
    ("Tetrachloroethene", "mg/L", 0.04, "Dry-cleaning solvent (PCE). Probable human carcinogen. Liver and kidney damage.", "Air stripping or GAC. Assess groundwater plumes."),
    ("Toluene", "mg/L", 0.7, "Solvent/Petrochemical. Central nervous system depressant. Liver/kidney damage.", "Air stripping or GAC."),
    ("Trichloroacetate", "mg/L", 0.2, "Disinfection by-product (HAA). Liver toxicity.", "Enhanced coagulation to remove organic precursors."),
    ("Trichloroethene", "mg/L", 0.02, "Solvent (TCE). Known human carcinogen.", "Air stripping or GAC."),
    ("2,4,6-Trichlorophenol", "mg/L", 0.2, "Preservative/Disinfection by-product. Probable carcinogen.", "GAC adsorption."),
    ("Trifluralin", "mg/L", 0.02, "Herbicide. Liver/kidney damage.", "GAC adsorption."),
    ("Uranium (U)", "mg/L", 0.03, "Naturally occurring radioactive metal. Severe chemical toxicity to the kidneys.", "Anion exchange, reverse osmosis, or lime softening."),
    ("Vinyl chloride", "ug/L", 0.3, "PVC breakdown product. Known potent human carcinogen (angiosarcoma of the liver).", "Air stripping. (GAC is ineffective for removal)."),
    ("Xylenes", "mg/L", 0.5, "Petrochemical solvent. Neurological effects and kidney damage.", "Air stripping or GAC.")
]

COMMON_TOP_20 = [
    "pH Level",
    "Temperature",
    "Turbidity",
    "Colour",
    "Conductivity",
    "Total Dissolved Solids (TDS)",
    "Dissolved Oxygen (DO)",
    "Total Hardness (CaCO3)",
    "Residual Chlorine (Free)",
    "Total Coliforms",
    "E. Coli",
    "Nitrate (NO3)",
    "Nitrite (NO2)",
    "Iron (Fe)",
    "Lead (Pb)",
    "Arsenic (As)",
    "Copper (Cu)",
    "Fluoride (F)",
    "Zinc (Zn)",
    "Sulfate (SO4)"
]

def generate():
    if not os.path.exists(DB_FILE):
        return

    with open(DB_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    parameters = data.get("parameters", [])
    
    # 1. Identify which names already exist to prevent duplicates
    existing_names = {p["name"].lower() for p in parameters}

    # 2. Append new parameters
    start_id = len(parameters) + 1
    for name, unit, limit, cons, sol in WHO_NEW_PARAMS:
        if name.lower() not in existing_names:
            parameters.append({
                "id": f"xchem_{start_id}",
                "name": name,
                "unit": unit,
                "physical_min": 0.0,
                "physical_max": max(limit * 10.0, 1000.0) if type(limit) in [float, int] else 100.0,
                "standards": [
                    {
                        "authority": "WHO Guidelines",
                        "standard_date": "2022-03-21",
                        "max_limit": limit,
                        "consequence": cons,
                        "solution": sol
                    }
                ]
            })
            start_id += 1

    # 3. Sort logic
    def sort_key(p):
        name = p["name"]
        # If in top 20, sort by its exact explicit index
        if name in COMMON_TOP_20:
            return (0, COMMON_TOP_20.index(name))
        # Otherwise, group by alphabetical (Tier 2)
        return (1, name.lower())

    parameters.sort(key=sort_key)
    
    data["parameters"] = parameters

    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Successfully populated and sorted {len(parameters)} specific parameters into {DB_FILE}!")

if __name__ == "__main__":
    generate()
