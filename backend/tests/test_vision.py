from app.knowledge_base.vision import analyze_chart_text


def test_chart_text_parsing():
    text = "Entry: 1930.5 SL 1912 TP 1965 Support: 1900 Resistance: 1950"
    result = analyze_chart_text(text)
    assert result["entry"] == 1930.5
    assert result["stop_loss"] == 1912.0
    assert result["take_profit"] == 1965.0
