import torch
import numpy as np
from NN import SpaceShooterNN

# Load the model
net = SpaceShooterNN()
net.load_state_dict(torch.load('space_shooter_weights.pth', weights_only=True))

# Metadata trackers
weight_names = []
bias_names = []
layer_sizes = []

with open("nn_weights.h", "w") as f:
    f.write("#ifndef NN_WEIGHTS_H\n#define NN_WEIGHTS_H\n\n")
    f.write("#include <stdint.h>\n\n") # Required for the uint16_t array

    # 1. WRITE THE MASSIVE DATA ARRAYS
    for name, tensor in net.state_dict().items():
        clean_name = name.replace('.', '_')
        
        # Intercept and store the architecture metadata
        if 'weight' in name:
            weight_names.append(clean_name)
            # If this is the very first layer, record the network's input size
            if len(layer_sizes) == 0:
                layer_sizes.append(tensor.shape[1]) 
            # Record the output size of this layer
            layer_sizes.append(tensor.shape[0])     
            
        elif 'bias' in name:
            bias_names.append(clean_name)

        # Flatten and write to C format
        flat_list = tensor.flatten().tolist()
        c_array = ", ".join([f"{val:.6f}f" for val in flat_list])
        f.write(f"const float {clean_name}[{tensor.numel()}] = {{\n    {c_array}\n}};\n\n")

    # 2. GENERATE THE DYNAMIC METADATA FOOTER
    num_layers = len(weight_names)
    
    # We find the largest node count (ignoring the input size at index 0)
    # This tells the STM32 exactly how big to make the Ping-Pong buffers
    max_layer_nodes = max(layer_sizes[1:]) 

    f.write("// NETWORK METADATA:\n")
    
    f.write(f"#define NUM_LAYERS {num_layers}\n")
    f.write(f"#define MAX_LAYER_NODES {max_layer_nodes}\n\n")

    # Generate the Layer Sizes array (e.g., {6, 32, 16, 6})
    sizes_str = ", ".join(map(str, layer_sizes))
    f.write(f"const uint16_t LAYER_SIZES[{len(layer_sizes)}] = {{{sizes_str}}};\n\n")

    # Generate the Pointers to the Arrays
    weights_str = ", ".join(weight_names)
    f.write(f"const float* const ALL_WEIGHTS[{num_layers}] = {{{weights_str}}};\n\n")

    biases_str = ", ".join(bias_names)
    f.write(f"const float* const ALL_BIASES[{num_layers}] = {{{biases_str}}};\n\n")

    f.write("#endif // NN_WEIGHTS_H\n")