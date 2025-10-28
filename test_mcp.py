"""Test script for MCP layer functionality.

Run with: python -m maternal-companion.test_mcp
"""
import json
from backend.mcp import process_agent_message, get_available_tools

def test_bleeding_scenario():
    """Test emergency bleeding scenario with multi-step tool calling."""
    print("\n" + "="*60)
    print("TEST 1: Emergency Bleeding Scenario")
    print("="*60)
    
    result = process_agent_message(
        user_message="I have heavy bleeding and feel dizzy",
        mode="mock",
        max_iterations=5
    )
    
    print(f"\n✓ Session ID: {result['session_id']}")
    print(f"✓ Final Response: {result['final_response']}")
    print(f"✓ Number of tool calls: {len(result['tool_calls'])}")
    
    for i, tool_call in enumerate(result['tool_calls'], 1):
        print(f"\n  Tool {i}: {tool_call['tool']}")
        print(f"    Arguments: {tool_call['arguments']}")
        print(f"    Success: {tool_call['success']}")
        print(f"    Result: {tool_call['result']}")
    
    # Verify expected behavior
    assert len(result['tool_calls']) == 3, "Should execute 3 tools"
    assert result['tool_calls'][0]['tool'] == "get_chw_for_area"
    assert result['tool_calls'][1]['tool'] == "send_alert"
    assert result['tool_calls'][2]['tool'] == "schedule_visit"
    
    print("\n✓ All assertions passed!")
    return result


def test_fever_scenario():
    """Test fever scenario with different tool chain."""
    print("\n" + "="*60)
    print("TEST 2: Fever Scenario")
    print("="*60)
    
    result = process_agent_message(
        user_message="I have a fever and headache",
        mode="mock",
        max_iterations=5
    )
    
    print(f"\n✓ Session ID: {result['session_id']}")
    print(f"✓ Final Response: {result['final_response']}")
    print(f"✓ Number of tool calls: {len(result['tool_calls'])}")
    
    for i, tool_call in enumerate(result['tool_calls'], 1):
        print(f"\n  Tool {i}: {tool_call['tool']}")
        print(f"    Success: {tool_call['success']}")
    
    # Verify expected behavior
    assert len(result['tool_calls']) == 3, "Should execute 3 tools"
    assert result['tool_calls'][0]['tool'] == "get_mother_status"
    assert result['tool_calls'][1]['tool'] == "get_chw_for_area"
    assert result['tool_calls'][2]['tool'] == "schedule_visit"
    
    print("\n✓ All assertions passed!")
    return result


def test_normal_scenario():
    """Test normal scenario with no tool calls."""
    print("\n" + "="*60)
    print("TEST 3: Normal Scenario (No Emergency)")
    print("="*60)
    
    result = process_agent_message(
        user_message="Baby is feeding well and sleeping",
        mode="mock",
        max_iterations=5
    )
    
    print(f"\n✓ Session ID: {result['session_id']}")
    print(f"✓ Final Response: {result['final_response']}")
    print(f"✓ Number of tool calls: {len(result['tool_calls'])}")
    
    # Verify expected behavior
    assert len(result['tool_calls']) == 0, "Should not call any tools"
    
    print("\n✓ All assertions passed!")
    return result


def test_available_tools():
    """Test getting available tool schemas."""
    print("\n" + "="*60)
    print("TEST 4: Available Tools Schema")
    print("="*60)
    
    tools = get_available_tools()
    
    print(f"\n✓ Number of tools: {len(tools)}")
    
    for tool in tools:
        print(f"\n  Tool: {tool['name']}")
        print(f"    Description: {tool['description']}")
        print(f"    Required params: {tool['parameters'].get('required', [])}")
    
    assert len(tools) == 4, "Should have 4 tools"
    tool_names = [t['name'] for t in tools]
    assert "send_alert" in tool_names
    assert "schedule_visit" in tool_names
    assert "get_chw_for_area" in tool_names
    assert "get_mother_status" in tool_names
    
    print("\n✓ All assertions passed!")
    return tools


def test_reasoning_trace():
    """Test reasoning trace structure and logging."""
    print("\n" + "="*60)
    print("TEST 5: Reasoning Trace Structure")
    print("="*60)
    
    result = process_agent_message(
        user_message="I have heavy bleeding",
        mode="mock",
        max_iterations=5
    )
    
    reasoning = result['reasoning']
    
    print("\n✓ Reasoning trace keys:")
    for key in reasoning.keys():
        print(f"  - {key}")
    
    print(f"\n✓ Number of reasoning steps: {len(reasoning['reasoning_steps'])}")
    print(f"✓ Iterations: {reasoning['iterations']}")
    print(f"✓ Mode: {reasoning['mode']}")
    
    # Verify structure
    assert 'session_id' in reasoning
    assert 'timestamp' in reasoning
    assert 'user_message' in reasoning
    assert 'reasoning_steps' in reasoning
    assert 'tool_calls' in reasoning
    assert 'final_response' in reasoning
    
    # Check reasoning steps have correct structure
    for step in reasoning['reasoning_steps']:
        assert 'step' in step
        assert 'action' in step
        assert 'timestamp' in step
    
    print("\n✓ All assertions passed!")
    
    # Pretty print a sample reasoning step
    print("\n✓ Sample reasoning step:")
    print(json.dumps(reasoning['reasoning_steps'][1], indent=2))
    
    return reasoning


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("MCP LAYER TESTING SUITE")
    print("="*60)
    
    try:
        # Run all tests
        test_available_tools()
        test_bleeding_scenario()
        test_fever_scenario()
        test_normal_scenario()
        test_reasoning_trace()
        
        print("\n" + "="*60)
        print("✓ ALL TESTS PASSED SUCCESSFULLY!")
        print("="*60)
        print("\nThe MCP layer is working correctly:")
        print("  ✓ Multi-step tool calling")
        print("  ✓ Emergency detection and response")
        print("  ✓ Reasoning trace logging")
        print("  ✓ Tool schema generation")
        print("  ✓ Mock mode operation")
        print("\nReady for integration with NVIDIA Nemotron via NIM!")
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        raise


if __name__ == "__main__":
    main()
