def create_progress_tab(df):
    """Create combined progress tab with enumerator and species progress"""
    
    tab1, tab2 = st.tabs(["👥 Enumerator Progress", "🌱 Species Progress"])
    
    with tab1:
        st.markdown("### 👥 Enumerator Progress Tracking")
        
        enum_progress = calculate_enumerator_progress(df)
        
        if not enum_progress.empty:
            # Overall metrics
            col1, col2, col3, col4 = st.columns(4)
            
            total_enum = len(enum_progress)
            total_surveys = enum_progress['actual_count'].sum()
            target_total = total_enum * 70
            overall_progress = (total_surveys / target_total * 100) if target_total > 0 else 0
            
            with col1:
                st.metric("Total Enumerators", total_enum)
            with col2:
                st.metric("Total Surveys", f"{total_surveys:,}")
            with col3:
                st.metric("Target Total", f"{target_total:,}")
            with col4:
                st.metric("Overall Progress", f"{overall_progress:.1f}%")
            
            st.markdown("---")
            
            # Surveys completed by enumerator - full width
            fig_surveys = px.bar(
                enum_progress,  # Use full dataset, not just top 20
                x='username',
                y='actual_count',
                title="Surveys Completed by Enumerator",
                labels={'actual_count': 'Surveys Completed', 'username': 'Enumerator'},
                color='actual_count',
                color_continuous_scale='blues'
            )
            fig_surveys.update_layout(xaxis_tickangle=-45)
            fig_surveys.add_hline(y=70, line_dash="dash", line_color="red",
                                  annotation_text="Target", annotation_position="top left")
            st.plotly_chart(fig_surveys, use_container_width=True, key="surveys_by_enumerator_chart_full")

            st.markdown("---")
            st.markdown("#### 🎯 Enumerator Progress Gauges (on demand)")
            st.info("Select one or more enumerators below to render their progress gauges. Leave empty to skip rendering.")

            enum_list = enum_progress['username'].dropna().unique().tolist()
            enum_sorted = enum_progress['username'].dropna().tolist()

            # Let user choose Top N for auto-select (min 1, max 12). Default preference: 6
            top_n = st.number_input(
                "Top N to auto-select:",
                min_value=1,
                max_value=12,
                value=6,
                step=1,
                help="Number of top enumerators to auto-select when the checkbox is enabled (max 12)."
            )

            auto_select_top = st.checkbox(
                f"Auto-select top {int(top_n)} enumerators",
                value=False,
                help="Automatically select the top N enumerators by surveys completed"
            )

            default_selection = enum_sorted[:int(top_n)] if auto_select_top else []

            selected_gauges = st.multiselect(
                f"Select enumerators to show gauges (search) — max 12:",
                enum_sorted,
                default=default_selection,
                help="Start typing to search enumerators. Only up to 12 selections will be rendered to avoid layout issues.",
                key="enumerator_gauge_selector"
            )

            # Enforce a hard limit of 12 rendered gauges to protect layout and performance
            if len(selected_gauges) > 12:
                st.warning("You selected more than 12 enumerators; only the first 12 will be displayed to avoid layout issues.")
                selected_gauges = selected_gauges[:12]

            if selected_gauges:
                gauges_per_row = 4
                cols = None
                for i, username in enumerate(selected_gauges):
                    row = enum_progress[enum_progress['username'] == username].iloc[0]
                    actual = float(row['actual_count'])
                    target = float(row['target']) if 'target' in row else 70.0
                    progress_pct = (actual / target * 100) if target > 0 else 0

                    if i % gauges_per_row == 0:
                        cols = st.columns(gauges_per_row)

                    # Build a small horizontal bar chart showing Completed vs Remaining
                    bar_df = pd.DataFrame({
                        'Category': ['Completed', 'Remaining'],
                        'Count': [actual, max(target - actual, 0.0)]
                    })

                    fig_g = px.bar(
                        bar_df,
                        x='Count',
                        y='Category',
                        orientation='h',
                        color='Category',
                        color_discrete_map={'Completed': '#2E8B57', 'Remaining': '#d3d3d3'},
                        title=f"{username} ({progress_pct:.1f}%)",
                        labels={'Count': 'Surveys', 'Category': ''}
                    )
                    fig_g.update_layout(showlegend=False, margin=dict(l=10, r=10, t=30, b=10), height=180)

                    # safe key
                    safe_username = str(username).replace(' ', '_')
                    cols[i % gauges_per_row].plotly_chart(fig_g, use_container_width=True, key=f"enum_progress_bar_{i}_{safe_username}")
            
            # Detailed table
            st.markdown("#### 📋 Detailed Progress Table")
            display_df = enum_progress.copy()
            display_df['Progress (%)'] = display_df['progress_pct'].round(1)
            display_df['Completed/Target'] = display_df['actual_count'].astype(str) + '/' + display_df['target'].astype(str)
            display_df = display_df[['username', 'Completed/Target', 'Progress (%)', 'remaining']]
            display_df.columns = ['Enumerator', 'Completed/Target', 'Progress (%)', 'Remaining']
            
            st.dataframe(display_df, use_container_width=True, height=400)
            
        else:
            st.info("No enumerator progress data available.")
    
    with tab2:
        st.markdown("### 🌱 Species Progress Tracking")
        
        progress_df = calculate_species_progress(df)
        
        if not progress_df.empty:
            # Overall metrics
            col1, col2, col3, col4 = st.columns(4)
            
            total_target = progress_df['target_sample'].sum()
            total_actual = progress_df['actual_count'].sum()
            overall_species_progress = (total_actual / total_target * 100) if total_target > 0 else 0
            completed_targets = progress_df[progress_df['progress_pct'] >= 100].shape[0]
            
            with col1:
                st.metric("Total Species", len(progress_df))
            with col2:
                st.metric("Total Surveys", f"{total_actual:,}")
            with col3:
                st.metric("Total Target", f"{total_target:,}")
            with col4:
                st.metric("Overall Progress", f"{overall_species_progress:.1f}%")
            
            st.markdown("---")
            
            # Progress visualization as gauges (Actual vs Target) per species
            st.markdown("#### 🎯 Species Progress Gauges")
            gauges_per_row = 3
            # Iterate rows in progress_df and create a gauge per row
            for i, r in progress_df.reset_index(drop=True).iterrows():
                if i % gauges_per_row == 0:
                    gauge_cols = st.columns(gauges_per_row)
                
                species_label = f"{r['species'].upper()}"
                actual = float(r['actual_count'])
                target = float(r['target_sample']) if r.get('target_sample', 0) > 0 else 1
                progress_pct = (actual / target * 100) if target > 0 else 0
                
                # Determine gauge color based on progress percentage
                if progress_pct >= 80:
                    gauge_color = '#2E8B57'  # Green - Good progress
                elif progress_pct >= 50:
                    gauge_color = '#FFA500'  # Orange/Yellow - Moderate progress
                else:
                    gauge_color = '#FF4B4B'  # Red - Low progress

                fig_g = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=actual,
                    number={'valueformat':',d', 'font': {'size': 20}},
                    delta={'reference': target, 'relative': False, 'valueformat':',d'},
                    title={'text': f"{species_label}<br><span style='font-size:0.8em;color:gray'>{progress_pct:.1f}% Complete</span>", 'font': {'size': 16}},
                    gauge={
                        'axis': {'range': [0, target], 'tickwidth': 1, 'tickcolor': "darkblue"},
                        'bar': {'color': gauge_color},
                        'bgcolor': "white",
                        'borderwidth': 2,
                        'bordercolor': "gray",
                        'steps': [
                            {'range': [0, target * 0.5], 'color': '#FFE6E6'},  # Light red
                            {'range': [target * 0.5, target * 0.8], 'color': '#FFF6E6'},  # Light orange
                            {'range': [target * 0.8, target], 'color': '#E6F4EA'}  # Light green
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': target
                        }
                    }
                ))
                
                fig_g.update_layout(
                    height=300,
                    margin=dict(l=20, r=20, t=60, b=20)
                )
                
                gauge_cols[i % gauges_per_row].plotly_chart(fig_g, use_container_width=True, key=f"species_gauge_{i}_{r['species']}")
            
            # Progress bars for quick visual overview
            st.markdown("#### 📊 Progress Overview")
            
            # Create progress bars for each species
            for idx, row in progress_df.iterrows():
                progress_pct = row['progress_pct']
                actual = row['actual_count']
                target = row['target_sample']
                
                # Determine progress bar color
                if progress_pct >= 80:
                    progress_class = "progress-high"
                elif progress_pct >= 50:
                    progress_class = "progress-medium"
                else:
                    progress_class = "progress-low"
                
                col1, col2, col3 = st.columns([2, 6, 2])
                with col1:
                    st.write(f"**{row['species'].upper()}**")
                with col2:
                    st.progress(progress_pct / 100)
                with col3:
                    st.markdown(f'<div class="{progress_class}">{progress_pct:.1f}%</div>', unsafe_allow_html=True)
                
                # Show actual/target numbers
                st.caption(f"Actual: {actual:,} / Target: {target:,} | Remaining: {max(target - actual, 0):,}")
                st.markdown("---")
            
            # Detailed table
            st.markdown("#### 📋 Species Progress Details")
            display_df = progress_df.copy()
            display_df['Progress'] = display_df['progress_pct'].round(1).astype(str) + '%'
            display_df['Actual/Target'] = display_df['actual_count'].astype(str) + '/' + display_df['target_sample'].astype(str)
            display_df = display_df[['species', 'Actual/Target', 'Progress', 'remaining']]
            display_df.columns = ['Species', 'Actual/Target', 'Progress (%)', 'Remaining']
            display_df = display_df.sort_values(['Species'])
            
            # Add color coding to the table
            def color_progress_cells(val):
                if 'Progress' in val:
                    try:
                        pct = float(val.replace('%', ''))
                        if pct >= 80:
                            return 'background-color: #2E8B57; color: white; font-weight: bold'
                        elif pct >= 50:
                            return 'background-color: #FFA500; color: white; font-weight: bold'
                        else:
                            return 'background-color: #FF4B4B; color: white; font-weight: bold'
                    except:
                        return ''
                return ''
            
            styled_df = display_df.style.applymap(color_progress_cells, subset=['Progress (%)'])
            st.dataframe(styled_df, use_container_width=True)
            
        else:
            st.info("No species progress data available.")