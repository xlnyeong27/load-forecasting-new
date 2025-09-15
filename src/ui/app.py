import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import plotly.graph_objects as go
import plotly.express as px
warnings.filterwarnings('ignore')

# Helper function to read different file formats
def read_uploaded_file(file):
    """Read uploaded file based on its extension"""
    if file.name.endswith('.csv'):
        return pd.read_csv(file)
    elif file.name.endswith(('.xls', '.xlsx')):
        return pd.read_excel(file)
    else:
        raise ValueError("Unsupported file format. Please upload CSV, XLS, or XLSX files.")

def _auto_detect_columns(df):
    """
    Auto-detect timestamp and power columns based on common patterns.
    Returns tuple of (timestamp_col, power_col)
    """
    timestamp_col = None
    power_col = None
    
    # Auto-detect timestamp column
    for col in df.columns:
        col_lower = col.lower()
        
        # Check for common timestamp column names
        timestamp_keywords = ['date', 'time', 'timestamp', 'datetime', 'dt', 'period']
        if any(keyword in col_lower for keyword in timestamp_keywords):
            timestamp_col = col
            break
            
        # If no keyword match, check if column contains datetime-like values
        if timestamp_col is None:
            try:
                pd.to_datetime(df[col].iloc[:5], errors='raise')
                timestamp_col = col
                break
            except:
                continue
    
    # Auto-detect power column
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    for col in numeric_cols:
        col_lower = col.lower()
        
        # Check for common power/demand column names
        power_keywords = ['power', 'kw', 'kilowatt', 'demand', 'load', 'consumption', 'kwh']
        if any(keyword in col_lower for keyword in power_keywords):
            power_col = col
            break
            
    # If no keyword match, use first numeric column as fallback
    if power_col is None and numeric_cols:
        power_col = numeric_cols[0]
    
    return timestamp_col, power_col

def _process_dataframe(df, timestamp_col):
    """Process the dataframe with timestamp parsing, sorting validation, and indexing."""
    df_processed = df.copy()
    
    # Parse timestamp column
    df_processed[timestamp_col] = pd.to_datetime(df_processed[timestamp_col], errors='coerce')
    
    # Remove rows with invalid timestamps
    initial_rows = len(df_processed)
    df_processed = df_processed.dropna(subset=[timestamp_col])
    final_rows = len(df_processed)
    
    if final_rows < initial_rows:
        st.warning(f"Removed {initial_rows - final_rows} rows with invalid timestamps")
    
    # Sort by timestamp
    df_processed = df_processed.sort_values(timestamp_col)
    
    # Set timestamp as index
    df_processed.set_index(timestamp_col, inplace=True)
    
    return df_processed

def _configure_data_inputs(df):
    """Configure data inputs including column selection."""
    st.subheader("Data Configuration")
    
    # Auto-detect columns
    auto_timestamp_col, auto_power_col = _auto_detect_columns(df)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Column Selection**")
        
        # Auto-selected timestamp column with option to override
        timestamp_options = list(df.columns)
        
        if auto_timestamp_col:
            try:
                timestamp_index = timestamp_options.index(auto_timestamp_col)
            except ValueError:
                timestamp_index = 0
        else:
            timestamp_index = 0
        
        timestamp_col = st.selectbox(
            "Timestamp column (auto-detected):", 
            timestamp_options, 
            index=timestamp_index,
            key="select_timestamp_col",
            help="Auto-detected based on datetime patterns. Change if incorrect."
        )
        
        # Auto-selected power column with option to override
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if auto_power_col and auto_power_col in numeric_cols:
            try:
                power_index = numeric_cols.index(auto_power_col)
            except ValueError:
                power_index = 0
        else:
            power_index = 0
        
        power_col = st.selectbox(
            "Power (kW) column (auto-detected):", 
            numeric_cols, 
            index=power_index,
            key="select_power_col",
            help="Auto-detected based on column names containing 'power', 'kw', 'demand', etc."
        )
    
    with col2:
        st.markdown("**Data Info**")
        st.write(f"**Rows:** {len(df):,}")
        st.write(f"**Columns:** {len(df.columns)}")
        if timestamp_col:
            try:
                date_range = pd.to_datetime(df[timestamp_col])
                st.write(f"**Date Range:** {date_range.min()} to {date_range.max()}")
                
                # Detect current data interval
                if len(date_range) > 1:
                    intervals = date_range.diff().dropna()
                    if len(intervals) > 0:
                        median_interval = intervals.median()
                        current_interval_mins = median_interval.total_seconds() / 60
                        st.write(f"**Current Interval:** {current_interval_mins:.0f} minutes")
                    else:
                        current_interval_mins = 30  # Default fallback
                        st.write(f"**Current Interval:** Unable to detect (assuming 30 mins)")
                else:
                    current_interval_mins = 30  # Default fallback
                    st.write(f"**Current Interval:** Single data point (assuming 30 mins)")
            except:
                st.write("**Date Range:** Could not parse timestamps")
                current_interval_mins = 30  # Default fallback
        else:
            current_interval_mins = 30  # Default fallback
        
        # Sampling interval selector
        st.markdown("**Sampling Configuration**")
        
        # Create interval options from 5 minutes to current interval
        max_interval = max(30, int(current_interval_mins)) if 'current_interval_mins' in locals() else 30
        
        # Generate interval options: 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, etc.
        interval_options = []
        for i in range(5, min(max_interval + 1, 121), 5):  # Up to 120 minutes (2 hours) max
            interval_options.append(i)
        
        # Add current interval if it's not in the list
        if current_interval_mins not in interval_options and current_interval_mins <= 120:
            interval_options.append(int(current_interval_mins))
            interval_options.sort()
        
        # Default to current interval or 30 minutes
        default_interval = int(current_interval_mins) if current_interval_mins in interval_options else 30
        if default_interval not in interval_options:
            default_interval = 30
        
        try:
            default_index = interval_options.index(default_interval)
        except ValueError:
            default_index = interval_options.index(30) if 30 in interval_options else 0
        
        selected_interval = st.selectbox(
            "Target Sampling Interval (minutes):",
            options=interval_options,
            index=default_index,
            key="sampling_interval",
            help="Select the desired sampling frequency for interpolation. Current data interval is shown above."
        )
        
        # Show interpolation info
        if selected_interval < current_interval_mins:
            interpolation_factor = current_interval_mins / selected_interval
            st.info(f"📈 **Upsampling**: {interpolation_factor:.1f}x more data points will be created through interpolation")
        elif selected_interval > current_interval_mins:
            downsampling_factor = selected_interval / current_interval_mins
            st.info(f"📉 **Downsampling**: Data will be aggregated by factor of {downsampling_factor:.1f}")
        else:
            st.info(f"✅ **No resampling**: Current interval matches target interval")
    
    return timestamp_col, power_col, selected_interval

def _perform_data_interpolation(df_processed, power_col, target_interval_minutes):
    """
    Perform data interpolation based on target sampling interval.
    
    Args:
        df_processed: DataFrame with datetime index and power column
        power_col: Name of the power column
        target_interval_minutes: Target sampling interval in minutes
    
    Returns:
        tuple: (interpolated_df, interpolation_info)
    """
    
    # Detect current interval
    if len(df_processed) > 1:
        current_intervals = df_processed.index.to_series().diff().dropna()
        current_interval_minutes = current_intervals.median().total_seconds() / 60
    else:
        current_interval_minutes = 30  # Default fallback
    
    # Create target frequency string for pandas resample
    target_freq = f"{target_interval_minutes}T"  # T = minutes in pandas frequency
    
    interpolation_info = {
        'original_length': len(df_processed),
        'original_interval': current_interval_minutes,
        'target_interval': target_interval_minutes,
        'method': 'none'
    }
    
    # Determine interpolation method
    if abs(target_interval_minutes - current_interval_minutes) < 0.1:
        # No interpolation needed
        interpolated_df = df_processed.copy()
        interpolation_info['method'] = 'none'
        interpolation_info['new_length'] = len(interpolated_df)
        
    elif target_interval_minutes < current_interval_minutes:
        # Upsampling (interpolation) - create more data points
        try:
            # Create new time index with target frequency
            start_time = df_processed.index.min()
            end_time = df_processed.index.max()
            new_index = pd.date_range(start=start_time, end=end_time, freq=target_freq)
            
            # Combine original timestamps with new regular intervals
            combined_index = df_processed.index.union(new_index).sort_values()
            
            # Reindex to include all timestamps (original + new)
            interpolated_df = df_processed.reindex(combined_index)
            
            # Interpolate missing values using linear interpolation based on time
            interpolated_df[power_col] = interpolated_df[power_col].interpolate(method='time')
            
            # Keep all points (original + interpolated) for a complete dataset
            # This preserves the original data points while adding interpolated ones
            
            interpolation_info['method'] = 'upsampling'
            interpolation_info['interpolation_type'] = 'linear_time_combined'
            interpolation_info['new_length'] = len(interpolated_df)
            
        except Exception as e:
            # Fallback to original data if interpolation fails
            interpolated_df = df_processed.copy()
            interpolation_info['method'] = 'failed'
            interpolation_info['error'] = str(e)
            interpolation_info['new_length'] = len(interpolated_df)
            
    else:
        # Downsampling (aggregation) - reduce data points
        try:
            # Resample to target frequency using mean aggregation
            interpolated_df = df_processed.resample(target_freq).agg({
                power_col: 'mean'
            }).dropna()
            
            interpolation_info['method'] = 'downsampling'
            interpolation_info['aggregation_type'] = 'mean'
            interpolation_info['new_length'] = len(interpolated_df)
            
        except Exception as e:
            # Fallback to original data if resampling fails
            interpolated_df = df_processed.copy()
            interpolation_info['method'] = 'failed'
            interpolation_info['error'] = str(e)
            interpolation_info['new_length'] = len(interpolated_df)
    
    return interpolated_df, interpolation_info

st.set_page_config(page_title="Load Forecasting", layout="wide")
st.title("Load Forecasting")

# Main upload interface
st.markdown("""
**Upload your load forecasting data** to get started. Supported formats: CSV, Excel (XLS/XLSX)

Expected data should contain:
- **Timestamp column**: Date/time information
- **Power/Load column**: Energy demand values (kW)
""")

uploaded_file = st.file_uploader(
    "Upload your data file", 
    type=["csv", "xls", "xlsx"], 
    key="load_forecast_file_uploader"
)

if uploaded_file:
    try:
        # Read the uploaded file
        df = read_uploaded_file(uploaded_file)
        st.success(f"✅ File uploaded successfully! ({len(df)} rows, {len(df.columns)} columns)")
        
        # Configure data inputs
        timestamp_col, power_col, selected_interval = _configure_data_inputs(df)
        
        if timestamp_col and power_col:
            # Process the dataframe
            df_processed = _process_dataframe(df, timestamp_col)
            
            # Perform interpolation based on selected interval
            df_interpolated, interpolation_info = _perform_data_interpolation(df_processed, power_col, selected_interval)
            
            # Store processed and interpolated data in session state
            st.session_state['processed_dataframe'] = df_processed
            st.session_state['interpolated_dataframe'] = df_interpolated
            st.session_state['selected_power_column'] = power_col
            st.session_state['target_sampling_interval'] = selected_interval
            st.session_state['interpolation_info'] = interpolation_info
            
            # Display data preview
            st.subheader("📊 Data Preview")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Original Data Sample**")
                st.dataframe(df.head(10), use_container_width=True)
            
            with col2:
                st.markdown("**Interpolated Data Sample**")
                preview_df = df_interpolated[[power_col]].head(10)
                st.dataframe(preview_df, use_container_width=True)
            
            # Interpolation results
            st.subheader("🔄 Interpolation Results")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Original Points", f"{interpolation_info['original_length']:,}")
            
            with col2:
                st.metric("Interpolated Points", f"{interpolation_info['new_length']:,}")
            
            with col3:
                change = interpolation_info['new_length'] - interpolation_info['original_length']
                st.metric("Change", f"{change:+,}")
            
            with col4:
                if interpolation_info['original_length'] > 0:
                    ratio = interpolation_info['new_length'] / interpolation_info['original_length']
                    st.metric("Ratio", f"{ratio:.2f}x")
                else:
                    st.metric("Ratio", "N/A")
            
            # Interpolation method info
            method = interpolation_info['method']
            if method == 'upsampling':
                st.success(f"✅ **Upsampling Applied**: Linear time interpolation added {change:,} additional data points between original points")
            elif method == 'downsampling':
                st.info(f"📉 **Downsampling Applied**: Mean aggregation reduced data by {abs(change):,} points")
            elif method == 'none':
                st.info("✅ **No Interpolation**: Target interval matches current data interval")
            elif method == 'failed':
                st.error(f"❌ **Interpolation Failed**: {interpolation_info.get('error', 'Unknown error')} - Using original data")
            
            # Visualization of interpolated data
            st.subheader("📈 Interpolated Data Visualization")
            
            # Create comparison plot showing original vs interpolated data
            def create_interpolation_plot(df_original, df_interpolated, power_col, max_points=200):
                """Create a plot comparing original and interpolated data"""
                
                # Limit data points for better visualization performance
                if len(df_interpolated) > max_points:
                    # Sample evenly across the dataset
                    step = len(df_interpolated) // max_points
                    df_plot = df_interpolated.iloc[::step]
                    st.info(f"📊 Showing every {step} data points ({len(df_plot)} total) for better visualization performance")
                else:
                    df_plot = df_interpolated
                
                # Create the plot
                fig = go.Figure()
                
                # Separate original points from interpolated points in the combined dataset
                original_timestamps = set(df_original.index)
                
                # Split interpolated data into original and new points
                original_mask = df_plot.index.isin(original_timestamps)
                df_original_points = df_plot[original_mask]
                df_new_points = df_plot[~original_mask]
                
                # Add all data as a continuous line first (light gray background)
                fig.add_trace(go.Scatter(
                    x=df_plot.index,
                    y=df_plot[power_col],
                    mode='lines',
                    name='Complete Dataset',
                    line=dict(color='lightgray', width=1),
                    hoverinfo='skip',
                    showlegend=False
                ))
                
                # Add original data points (larger, blue markers)
                if len(df_original_points) > 0:
                    fig.add_trace(go.Scatter(
                        x=df_original_points.index,
                        y=df_original_points[power_col],
                        mode='markers',
                        name='Original Data Points',
                        marker=dict(size=10, color='blue', symbol='circle', line=dict(width=2, color='darkblue')),
                        hovertemplate='Original<br>Time: %{x}<br>Load: %{y:.2f} kW<extra></extra>'
                    ))
                
                # Add interpolated data points (smaller, red markers)
                if len(df_new_points) > 0:
                    fig.add_trace(go.Scatter(
                        x=df_new_points.index,
                        y=df_new_points[power_col],
                        mode='markers',
                        name='Interpolated Points',
                        marker=dict(size=6, color='red', symbol='diamond'),
                        hovertemplate='Interpolated<br>Time: %{x}<br>Load: %{y:.2f} kW<extra></extra>'
                    ))
                
                # Update layout
                fig.update_layout(
                    title=f'Load Data: Original Points + Interpolated Points ({selected_interval}-minute intervals)',
                    xaxis_title='Time',
                    yaxis_title='Power Load (kW)',
                    height=500,
                    hovermode='x unified',
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    )
                )
                
                return fig
            
            # Display the plot
            interpolation_plot = create_interpolation_plot(df_processed, df_interpolated, power_col)
            st.plotly_chart(interpolation_plot, use_container_width=True)
            
            # Plot details
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Plot Method", "Dots + Lines")
            
            with col2:
                original_color = "🔵 Blue Circles (Original Points)"
                interpolated_color = "🔴 Red Diamonds (Interpolated Points)"
                background_line = "⚪ Gray Line (Complete Dataset)"
                st.write(f"**{original_color}**")
                st.write(f"**{interpolated_color}**")
                st.write(f"**{background_line}**")
            
            with col3:
                if interpolation_info['method'] == 'upsampling':
                    st.write("**Interpolation**: Linear Time")
                elif interpolation_info['method'] == 'downsampling':
                    st.write("**Aggregation**: Mean Values")
                else:
                    st.write("**Processing**: None Required")
            
            # Data statistics
            st.subheader("📈 Data Statistics")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Records", f"{len(df_interpolated):,}")
            
            with col2:
                if power_col in df_interpolated.columns:
                    max_power = df_interpolated[power_col].max()
                    st.metric("Max Power", f"{max_power:.2f} kW")
            
            with col3:
                if power_col in df_interpolated.columns:
                    avg_power = df_interpolated[power_col].mean()
                    st.metric("Avg Power", f"{avg_power:.2f} kW")
            
            with col4:
                date_range = (df_interpolated.index.max() - df_interpolated.index.min()).days
                st.metric("Date Range", f"{date_range} days")
            
            # Data quality checks
            st.subheader("🔍 Data Quality")
            
            quality_checks = []
            
            # Check for missing values
            missing_power = df_interpolated[power_col].isna().sum()
            if missing_power > 0:
                quality_checks.append(f"⚠️ {missing_power} missing power values")
            else:
                quality_checks.append("✅ No missing power values")
            
            # Check for negative values
            negative_power = (df_interpolated[power_col] < 0).sum()
            if negative_power > 0:
                quality_checks.append(f"⚠️ {negative_power} negative power values")
            else:
                quality_checks.append("✅ No negative power values")
            
            # Check data frequency
            try:
                freq = pd.infer_freq(df_interpolated.index[:100])
                if freq:
                    quality_checks.append(f"✅ Data frequency: {freq}")
                else:
                    quality_checks.append("⚠️ Irregular data frequency detected")
            except:
                quality_checks.append("⚠️ Could not determine data frequency")
            
            # Interpolation quality check
            if method == 'upsampling':
                quality_checks.append(f"✅ Interpolated to {selected_interval}-minute intervals")
            elif method == 'downsampling':
                quality_checks.append(f"✅ Aggregated to {selected_interval}-minute intervals")
            
            for check in quality_checks:
                st.write(check)
            
            # Data table for forecasting analysis
            st.subheader("📋 Load Data Table for Forecasting")
            st.markdown("*Data formatted for rate of change forecasting method*")
            
            # Create formatted table
            def create_load_data_table(df_processed, power_col):
                """Create a formatted table showing load data for forecasting"""
                
                # Create a copy for table formatting
                table_data = []
                
                for i, (timestamp, row) in enumerate(df_processed.iterrows()):
                    # Calculate end time (next timestamp or add inferred interval)
                    if i < len(df_processed) - 1:
                        next_timestamp = df_processed.index[i + 1]
                        end_time = next_timestamp
                    else:
                        # For last row, estimate interval from previous rows
                        if len(df_processed) > 1:
                            interval = df_processed.index[i] - df_processed.index[i-1]
                            end_time = timestamp + interval
                        else:
                            # Single row case - assume 1 hour interval
                            end_time = timestamp + pd.Timedelta(hours=1)
                    
                    # Extract components
                    start_date = timestamp.strftime('%Y-%m-%d')
                    start_time = timestamp.strftime('%H:%M:%S')
                    end_date = end_time.strftime('%Y-%m-%d')
                    end_time_str = end_time.strftime('%H:%M:%S')
                    general_load = row[power_col]
                    
                    # Calculate rate of change (kW per hour)
                    if i > 0:
                        previous_load = df_processed.iloc[i-1][power_col]
                        time_diff = timestamp - df_processed.index[i-1]
                        time_diff_hours = time_diff.total_seconds() / 3600  # Convert to hours
                        
                        if time_diff_hours > 0:
                            rate_of_change = (general_load - previous_load) / time_diff_hours
                        else:
                            rate_of_change = 0.0
                        
                        # Add validation: Check if time difference is reasonable
                        expected_interval_hours = selected_interval / 60.0  # Convert minutes to hours
                        time_diff_minutes = time_diff_hours * 60
                        
                        # Flag if time difference is significantly different from expected
                        if abs(time_diff_minutes - selected_interval) > (selected_interval * 0.1):  # 10% tolerance
                            # This might happen at data boundaries or gaps
                            pass  # Could add logging here if needed
                            
                    else:
                        # First row - no previous data point
                        rate_of_change = 0.0
                    
                    table_data.append({
                        'Date': start_date,
                        'Start Time': start_time,
                        'End Date': end_date,
                        'End Time': end_time_str,
                        'General Load (kW)': general_load,
                        'Rate of Change (kW/h)': rate_of_change
                    })
                
                return pd.DataFrame(table_data)
            
            # Generate and display the table using interpolated data
            load_table = create_load_data_table(df_interpolated, power_col)
            
            # Add diagnostic section for rate of change validation
            with st.expander("🔍 Rate of Change Calculation Diagnostics", expanded=False):
                st.markdown("**Validate the rate of change calculations:**")
                
                # Show sample calculations
                if len(df_interpolated) >= 5:
                    sample_data = []
                    for i in range(min(10, len(df_interpolated))):
                        timestamp = df_interpolated.index[i]
                        current_load = df_interpolated.iloc[i][power_col]
                        
                        if i > 0:
                            prev_timestamp = df_interpolated.index[i-1]
                            prev_load = df_interpolated.iloc[i-1][power_col]
                            time_diff = timestamp - prev_timestamp
                            time_diff_hours = time_diff.total_seconds() / 3600
                            time_diff_minutes = time_diff.total_seconds() / 60
                            
                            if time_diff_hours > 0:
                                rate_of_change = (current_load - prev_load) / time_diff_hours
                            else:
                                rate_of_change = 0.0
                            
                            # Determine if this is an original or interpolated point
                            is_original = timestamp in df_processed.index
                            point_type = "Original" if is_original else "Interpolated"
                            
                            sample_data.append({
                                'Row': i + 1,
                                'Point Type': point_type,
                                'Time': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                                'Load (kW)': f"{current_load:.2f}",
                                'Prev Load (kW)': f"{prev_load:.2f}",
                                'Time Diff (min)': f"{time_diff_minutes:.1f}",
                                'Load Diff (kW)': f"{current_load - prev_load:.2f}",
                                'Rate (kW/h)': f"{rate_of_change:.3f}"
                            })
                        else:
                            sample_data.append({
                                'Row': i + 1,
                                'Point Type': "Original",
                                'Time': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                                'Load (kW)': f"{current_load:.2f}",
                                'Prev Load (kW)': "N/A",
                                'Time Diff (min)': "N/A",
                                'Load Diff (kW)': "N/A",
                                'Rate (kW/h)': "0.000"
                            })
                    
                    sample_df = pd.DataFrame(sample_data)
                    st.dataframe(sample_df, use_container_width=True)
                    
                    # Summary statistics
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        original_points = len(df_processed)
                        interpolated_points = len(df_interpolated) - len(df_processed)
                        st.metric("Original Points", original_points)
                        st.metric("Interpolated Points", interpolated_points)
                    
                    with col2:
                        if len(load_table) > 1:
                            rate_changes = load_table['Rate of Change (kW/h)'].iloc[1:]  # Skip first row (always 0)
                            avg_rate = rate_changes.mean()
                            std_rate = rate_changes.std()
                            st.metric("Avg Rate Change", f"{avg_rate:.3f} kW/h")
                            st.metric("Std Rate Change", f"{std_rate:.3f} kW/h")
                    
                    with col3:
                        # Check for reasonable rate values
                        extreme_rates = len(rate_changes[abs(rate_changes) > 1000]) if len(load_table) > 1 else 0
                        zero_rates = len(rate_changes[rate_changes == 0]) if len(load_table) > 1 else 0
                        st.metric("Extreme Rates (>1000)", extreme_rates)
                        st.metric("Zero Rates", zero_rates)
                    
                    # Validation notes
                    st.markdown("""
                    **✅ Rate of Change Logic Validation:**
                    - Rate = (Current Load - Previous Load) / Time Difference (hours)
                    - Time differences should match your target sampling interval
                    - Original points preserve actual load changes
                    - Interpolated points show smooth transitions between originals
                    - Extreme rates (>1000 kW/h) may indicate data quality issues
                    """)
                else:
                    st.warning("Need at least 5 data points for rate of change diagnostics")
            
            # Display table with pagination for large datasets
            if len(load_table) > 100:
                st.info(f"📊 Showing first 100 rows of {len(load_table):,} total records")
                display_table = load_table.head(100)
            else:
                display_table = load_table
            
            # Format the table for better display
            styled_table = display_table.style.format({
                'General Load (kW)': '{:.2f}',
                'Rate of Change (kW/h)': '{:.3f}'
            })
            
            st.dataframe(styled_table, use_container_width=True, height=400)
            
            # Export options
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("📥 Download Full Table as CSV"):
                    csv = load_table.to_csv(index=False)
                    st.download_button(
                        label="Click to Download",
                        data=csv,
                        file_name=f"load_data_table_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
            
            with col2:
                st.metric("Total Records", f"{len(load_table):,}")
                st.metric("Sampling Interval", f"{selected_interval} min")
            
            # Additional info for forecasting
            st.info(f"""
            **📈 Ready for Rate of Change Forecasting**
            
            This table shows your load data formatted for forecasting analysis:
            - **Date & Time Range**: Each row represents a time interval with start and end points
            - **General Load (kW)**: The power consumption during each interval (original + interpolated points)
            - **Rate of Change (kW/h)**: The change in power consumption per hour between consecutive intervals
            - **Target Sampling**: {selected_interval} minutes (linear time interpolation preserves original data trends)
            - **Interpolation Method**: Time-based linear interpolation fills gaps between original points without altering trends
            
            The improved interpolation preserves your original data points while adding intermediate values for better analysis granularity.
            """)
            
            st.success("🎉 Data is ready for load forecasting analysis!")
            
        else:
            st.error("Please select both timestamp and power columns to proceed.")
            
    except Exception as e:
        st.error(f"❌ Error processing file: {str(e)}")
        st.info("Please check your file format and try again.")

else:
    st.info("👆 Please upload a data file to get started.")
