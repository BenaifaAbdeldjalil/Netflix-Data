import csv 
import os 
import io

def split_csv(input_file, output_dir, max_size_mb=90):

# Créer le dossier automatiquement
    os.makedirs(output_dir, exist_ok=True)

    max_bytes = max_size_mb * 1024 * 1024

    with open(input_file, "r", encoding="utf-8-sig", newline="") as source:

        reader = csv.reader(source)
        header = next(reader)

        part = 1
        output = None
        writer = None

        def open_part(number):
            filename = os.path.join(
                output_dir,
                f"part_{number:03d}.csv"
            )

            file = open(filename, "w", encoding="utf-8", newline="")
            csv_writer = csv.writer(file)
            csv_writer.writerow(header)

            return file, csv_writer, filename

        output, writer, filename = open_part(part)

        for row in reader:

            buffer = io.StringIO(newline="")
            csv.writer(buffer).writerow(row)

            row_size = len(buffer.getvalue().encode("utf-8"))

            if output.tell() + row_size > max_bytes and output.tell() > len(
                ",".join(header).encode("utf-8")
            ):

                output.close()

                print(f"Saved: {filename}")

                part += 1
                output, writer, filename = open_part(part)

            writer.writerow(row)

        if output:
            output.close()
            print(f"Saved: {filename}")

    print(f"\nFinished! {part} CSV files saved in {output_dir}")
#split_csv( input_file="dataset/ratings.csv", output_dir="dataset/split/ratings", max_size_mb=90 )
split_csv( input_file="dataset/genome-scores.csv", output_dir="dataset/split/genome-scores", max_size_mb=90 )
