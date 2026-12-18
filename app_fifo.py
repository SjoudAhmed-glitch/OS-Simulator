"""Run with: streamlit run app_fifo.py"""
import streamlit as st
from fifo import fifo_page_replacement

st.set_page_config(page_title='Demand Paging & FIFO', page_icon='💾', layout='wide')
st.title('💾 Demand Paging & FIFO Page Replacement')
st.caption('Memory Management | Interactive FIFO Simulator')
st.info('Demand paging loads a requested page only when needed. If RAM is full, FIFO evicts the oldest loaded page.')

with st.form('fifo_form'):
    reference_text = st.text_input('Page Reference String', value='7, 0, 1, 2, 0, 3, 0, 4',
                                   help='Use commas or spaces between nonnegative page numbers.')
    frame_count = st.number_input('Number of Frames', min_value=1, max_value=100, value=3, step=1)
    run = st.form_submit_button('Run FIFO Simulation', type='primary')

if run:
    try:
        st.session_state['fifo_result'] = fifo_page_replacement(reference_text, int(frame_count))
    except ValueError as error:
        st.session_state.pop('fifo_result', None)
        st.error(str(error))

if 'fifo_result' in st.session_state:
    result = st.session_state['fifo_result']
    st.subheader('Simulation Summary')
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Page Faults', result['faults'])
    c2.metric('Page Hits', result['hits'])
    c3.metric('Fault Rate', f"{result['fault_rate']:.2f}%")
    c4.metric('Hit Rate', f"{result['hit_rate']:.2f}%")
    st.subheader('Frame Contents After Each Reference')
    st.dataframe(result['trace'], use_container_width=True, hide_index=True)
    st.subheader('Step-by-Step Visual Explanation')
    for _, row in result['trace'].iterrows():
        with st.expander(f"Step {row['Step']}: Page {row['Requested Page']} | {row['Result']}"):
            frame_columns = [col for col in result['trace'].columns if col.startswith('Frame ')]
            columns = st.columns(len(frame_columns))
            for col, name in zip(columns, frame_columns):
                col.metric(name, str(row[name]))
            if row['Result'] == 'Hit':
                st.success('Page is already in memory. FIFO order stays unchanged.')
            elif row['Evicted Page'] != '-':
                st.warning(f"Page fault: replaced oldest page {row['Evicted Page']}.")
            else:
                st.warning('Page fault: loaded page into an empty frame.')
            st.write('FIFO Queue (Oldest → Newest):', row['FIFO Queue (Oldest to Newest)'])
    st.caption('A page fault represents a missing page; this educational simulator does not perform actual disk I/O.')
