import sys
from writer import write_tcf_from_csv

def main():
    if len(sys.argv) != 3:
        print("Usage: python csv_to_custom.py input.csv output.tcf")
        return
    csv_path = sys.argv[1]
    out_path = sys.argv[2]
    write_tcf_from_csv(csv_path, out_path)
    print("Converted CSV ->", out_path)

if __name__ == '__main__':
    main()
