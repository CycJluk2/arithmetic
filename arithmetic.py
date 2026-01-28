import os
import struct
import time

class Range:
    def __init__(self, symb, count):
        self.symb = symb 
        self.count = count 
        self.lowb = 0 
        self.highb = 0 

def get_ranges(data): 
    counts = {}
    for char in data:
        counts[char] = counts.get(char, 0) + 1
    sorted_chars = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
    
    ranges = []
    curr = 0
    for char, count in sorted_chars: 
        r = Range(char, count)
        r.lowb = curr
        r.highb = curr + count
        ranges.append(r)
        curr = r.highb
    return ranges, counts

def encode(infile, outfile):
    start_time = time.time()
    with open(infile, 'rb') as f:
        data = f.read()
    if not data: return

    ranges, counts = get_ranges(data)
    total_count = ranges[-1].highb 
    
    low, high = 0, 65535
    firstq = 16384
    half = 32768
    thirdq = 49152
    
    bits_to_follow = 0
    bit_stream = []


    def send_bit(bit): 
        nonlocal bits_to_follow
        bit_stream.append(bit)
        while bits_to_follow > 0:
            bit_stream.append(1 - bit)
            bits_to_follow -= 1
    for char in data:
        r = next(r for r in ranges if r.symb == char)
        
        range_width = high - low + 1
        new_low = low + (r.lowb * range_width) // total_count 
        high = low + (r.highb * range_width) // total_count - 1
        low = new_low
        
        while True:
            if high < half:
                send_bit(0)
            elif low >= half:
                send_bit(1)
                low -= half
                high -= half
            elif low >= firstq and high < thirdq: 
                bits_to_follow += 1
                low -= firstq
                high -= firstq
            else:
                break
            low += low
            high += (high + 1)

    bits_to_follow += 1
    if low < firstq:
        send_bit(0)
    else:
        send_bit(1)

    with open(outfile, 'wb') as g:
        g.write(struct.pack('<I', len(counts)))
        for char, count in counts.items():
            g.write(struct.pack('<BI', char, count))
        
        byte_buffer = 0
        bit_count = 0

        
        for bit in bit_stream:
            byte_buffer = (byte_buffer << 1) | bit
            bit_count += 1
            if bit_count == 8:
                g.write(struct.pack('B', byte_buffer))
                byte_buffer = 0
                bit_count = 0
        if bit_count > 0:
            g.write(struct.pack('B', byte_buffer << (8 - bit_count)))
    end_time = time.time()
    
    input_size = os.path.getsize(infile)
    output_size = os.path.getsize(outfile)
    compress = (1 - (output_size / input_size)) * 100 
    
    print(f"Затраченное время: {end_time - start_time:.4f} сек.")
    print(f"Степень сжатия: {compress:.2f}%")


def decode(infile, outfile):
    start_time = time.time()
    with open(infile, 'rb') as f:
        header = f.read(4)
        if not header: return
        num_unique = struct.unpack('<I', header)[0]
        
        counts = {} 
        for _ in range(num_unique):
            char_data = f.read(1)
            count_data = f.read(4)
            char = struct.unpack('<B', char_data)[0]
            count = struct.unpack('<I', count_data)[0]
            counts[char] = count

        sorted_chars = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
        ranges = []
        curr = 0
        for char, count in sorted_chars:
            r = Range(char, count)
            r.lowb = curr
            r.highb = curr + count
            ranges.append(r)
            curr = r.highb
        
        total_count = ranges[-1].highb
     
        bit_stream = []
        for byte in f.read():
            for i in range(7, -1, -1):
                bit_stream.append((byte >> i) & 1)

    low, high = 0, 65535
    firstq, half, thirdq = 16384, 32768, 49152
    
    current_value = 0
    for i in range(16):
        bit = bit_stream[i] if i < len(bit_stream) else 0
        current_value = (current_value << 1) | bit
    
    next_bit_pos = 16
    decoded_data = bytearray()

    for _ in range(total_count):
        range_width = high - low + 1
        target_freq = ((current_value - low + 1) * total_count - 1) // range_width
        
        r = next(r for r in ranges if r.highb > target_freq)
        decoded_data.append(r.symb)
        
        new_low = low + (r.lowb * range_width) // total_count
        high = low + (r.highb * range_width) // total_count - 1
        low = new_low
        
        while True:
            if high < half:
                pass
            elif low >= half:
                low -= half; high -= half; current_value -= half
            elif low >= firstq and high < thirdq:
                low -= firstq; high -= firstq; current_value -= firstq
            else:
                break
            
            low += low
            high +=  (high + 1)
            new_bit = bit_stream[next_bit_pos] if next_bit_pos < len(bit_stream) else 0
            current_value = (current_value << 1) | new_bit
            next_bit_pos += 1

    with open(outfile, 'wb') as g:
        g.write(decoded_data)
    end_time = time.time()
    print(f"Затраченное время: {end_time - start_time:.4f} сек.")

choice = input("code/decode: ").strip()
        
if choice == 'code':
    infile = input("Введите путь к исходному файлу (txt): ").strip()
    outfile = input("Введите путь для сохранения сжатого файла (bin): ").strip()
            
    if not os.path.exists(infile):
        print(f"Ошибка: файл '{infile}' не найден")
            
    try:
        encode(infile, outfile)
        print("\nКодирование завершено успешно")
    except Exception as e:
        print(f"Ошибка при кодировании: {e}")
        
elif choice == 'decode':
    infile = input("Введите путь к сжатому файлу (bin): ").strip()
    outfile = input("Введите путь для сохранения текстового файла (txt): ").strip()
            
    if not os.path.exists(infile):
        print(f"Ошибка: файл '{infile}' не найден")
    
            
    try:
        decode(infile, outfile)
        print("\nДекодирование завершено успешно")
    except Exception as e:
        print(f"Ошибка при декодировании: {e}")
input()