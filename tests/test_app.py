from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_abre_demo_e_aplica_categoria():
    teste = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=25).run()
    assert not teste.exception
    assert teste.title[0].value == "DataPet Analytics"
    assert "fictícios" in teste.info[0].value
    assert teste.metric[0].value == "R$ 78.169,50"
    assert teste.metric[1].value == "582"
    teste.multiselect[0].set_value(["Higiene"]).run()
    assert not teste.exception
    assert 0 < int(teste.metric[1].value) < 582
