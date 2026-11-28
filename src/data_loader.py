import pandas as pd
import os

class DataLoader:
    def __init__(self, dataset_dir):
        self.dataset_dir = dataset_dir
        self.segments_df = pd.read_csv(os.path.join(dataset_dir, "segments.csv"))

    def get_segment_info(self, file_name, phase=None, label=None):
        """Get segment info based on filename and optionally phase or label."""
        df = self.segments_df[self.segments_df['file'] == file_name]
        if phase:
            df = df[df['phase'] == phase]
        if label:
            df = df[df['label'] == label]
        
        if df.empty:
            return None
        return df.iloc[0] # Return the first matching segment

    def load_segment_data(self, file_name, segment_info):
        "Load the data for a specific segment from a CSV file."
        file_path = os.path.join(self.dataset_dir, file_name)
        
        # Read the file. It has no headers and 3 columns.
        data = pd.read_csv(file_path, header=None, sep='\t', usecols=[0, 1, 2])
        
        # The columns are channel_1, channel_2, channel_3
        data.columns = ['channel_1', 'channel_2', 'channel_3']
        
        # Extract the segment based on start and end sample
        start = int(segment_info['start_sample'])
        end = int(segment_info['end_sample'])
        
        segment_data = data.iloc[start:end].copy()
        segment_data.reset_index(drop=True, inplace=True)
        return segment_data

    def load_full_file(self, file_name):
        "Load the entire data file."
        file_path = os.path.join(self.dataset_dir, file_name)
        data = pd.read_csv(file_path, header=None, sep='\t', usecols=[0, 1, 2])
        data.columns = ['channel_1', 'channel_2', 'channel_3']
        return data
