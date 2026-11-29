# Initialize the local catalog and import sample configurations on first startup.
mkdb campus-catalog
mkcon catalog-data /id --database=campus-catalog
import /seed/seed.json --database=campus-catalog --container=catalog-data --mode=upsert
