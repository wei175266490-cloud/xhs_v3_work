import streamlit as st

from storage.repo import list_clients, restore_client

st.header("回收站")

deleted = [c for c in list_clients(include_deleted=True) if c.get('deleted') == 1]

if not deleted:
    st.info("回收站为空")
else:
    st.subheader(f"已删除客户（{len(deleted)}）")
    for c in deleted:
        with st.container(border=True):
            cols = st.columns([3,2,2,2,1])
            cols[0].markdown(f"**{c['name']}**")
            cols[1].write(c['car_model'])
            cols[2].write(c['phone'])
            cols[3].write(c.get('status'))
            if cols[4].button("恢复", key=f"restore_{c['id']}"):
                restore_client(c['id'])
                st.success("已恢复")
                st.rerun()
