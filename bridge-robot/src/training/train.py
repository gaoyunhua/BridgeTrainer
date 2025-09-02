import torch
import torch.nn as nn
from training.dataset import BridgeDataset, BID_VOCAB, CARD_VOCAB
from training.model import BridgeModel
from torch.utils.data import DataLoader

from torch.nn.utils.rnn import pad_sequence
from torch.utils.data._utils.collate import default_collate

BATCH_SIZE = 32


def custom_collate1(batch):
    if not batch:
        return default_collate(batch)
    
    # Filter out invalid samples
    valid_samples = [sample for sample in batch if isinstance(sample, dict) and 'input' in sample and 'hand' in sample['input']]
    
    if not valid_samples:
        return default_collate(batch)
    
    # Ensure each sample in the batch is a dictionary with 'input' and 'hand' keys
    max_length = max(len(sample['input']['hand']) for sample in valid_samples)
    for sample in valid_samples:
        sample['input']['hand'] += ['PAD'] * (max_length - len(sample['input']['hand']))
    
    return default_collate(valid_samples)



def custom_collate_fn(batch):
    inputs = [item['input'] for item in batch]  # assuming each item is a dict
    outputs = [item['output'] for item in batch]

    # Pad sequences to the same length
    padded_inputs = pad_sequence(inputs, batch_first=True)   # shape: [batch_size, max_len, 10]
    #print (f"padded_inputs: {padded_inputs.shape}")
    #print (f"padded_inputs: {padded_inputs}")

    padded_outputs = pad_sequence(outputs, batch_first=True)
    #padded_outputs.squeeze(0)  # Ensure outputs are 2D if they are single-dimensional
    #padded_inputs.squeeze(0)s
    #print (f"padded_inputs: {padded_inputs.shape}")
    #print (f"padded_outputs: {padded_outputs.shape}")
    #padded_inputs = pad_sequence(inputs, batch_first=True)  # shape: [batch_size, seq_len, feature_dim]

    return {'input': padded_inputs, 'output': padded_outputs.float()}  # Ensure outputs are float tensors







training_dataset = BridgeDataset()

# Ensure the dataset is loaded correctly

def train_bridge_model(model, dataset=training_dataset, epochs=10, lr=1e-3, device='cpu'):
    dataloader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True,collate_fn=custom_collate_fn)  # Use custom collate function
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.CrossEntropyLoss()  # Change to CrossEntropyLoss if classification MSELoss
    model.to(device)  # Move model to the appropriate device
    model.train()  # Set model to training mode

    for epoch in range(epochs):
        total_loss = 0.0
        for batch in dataloader:
            if not isinstance(batch, dict):
                raise ValueError("Each batch must be a dictionary with 'input' and 'output' keys.")
            
            input_tensors = batch['input'].to(device)
            target_tensors = batch['output'].to(device)

            # Ensure input_tensors and target_tensors are correctly shaped
            if input_tensors.size(0) != target_tensors.size(0):
                raise ValueError(f"Batch size mismatch: input tensors have {input_tensors.size(0)} samples, but target tensors have {target_tensors.size(0)} samples.") 
            #print(f"input_tensors: {input_tensors.shape}, target_tensors: {target_tensors.shape}\n")
            #print(f"input_tensors: {input_tensors}, target_tensors: {target_tensors}\n")
            # Convert input tensors to the correct shape if necessary   

            #print("Input:", input_tensors,input_tensors.shape)
            #print("Target:", target_tensors,target_tensors.shape)

            #print(f"input_tensor: {input_tensor.shape}, target_tensor: {target_tensor.shape}")
            #print(f"input_tensor: {input_tensor}, {input_tensor.shape}")            
            #print(f"input_tensor: {input_tensor}")
            outputs = model(input_tensors)

            #if outputs.size(1)>3:
            #    print(f"Outputs: {torch.round(outputs[-4])},{outputs.shape}")
                #print(f"Outputs: {outputs}")
            #    print(f"Target:  {target_tensors[-4]},{target_tensors.shape}")

            loss = criterion(outputs, target_tensors)
            print(f"---->Loss : {loss}<-----") 
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)  # Gradient clipping
            optimizer.step()


            total_loss += loss.item()

        avg_loss = total_loss / len(dataloader)
        DEFAULT_EPOCHS=round(avg_loss/80+1)
        print(f"Epoch {epoch + 1}/{epochs}, Loss: {avg_loss:.4f}")
    training_dataset.clear()
    model.hibernate()  # Save the model state if needed
    print("Model Saved...")
    return model


