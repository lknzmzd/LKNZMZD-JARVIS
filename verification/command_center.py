"""Authenticated browser acceptance. Only run inside a disposable dashboard."""
import json
from pathlib import Path


def check_browser(origin, password, screenshots=None):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        page.set_default_timeout(30000)
        expect.set_options(timeout=20000)
        errors = []
        calls = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: calls.append(r.url))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
        page.add_init_script(r"""
            window.captures=0;
            window.SpeechRecognition=class {
                processLocally=false;
                start(){window.captures++;window.localCapture=this.processLocally;window.capture=this;}
                abort(){}
            };
            window.fakePhrase=text=>{
                const row=[{transcript:text}];row.isFinal=true;
                capture.onresult({results:[row]});capture.onend();
            };
            Object.defineProperty(window,'speechSynthesis',{value:{
                cancel(){},speak(u){this.last=u;},
                getVoices(){return [{lang:'en-US',name:'Local',localService:true,voiceURI:'local'}];}
            }});
            window.SpeechSynthesisUtterance=class{constructor(t){this.text=t;}};
            window.ports=0;window.writes=[];window.portClosed=false;
            Object.defineProperty(navigator,'serial',{value:{
                requestPort:async()=>{
                    window.ports++;
                    return {
                        open:async options=>{if(options.baudRate!==115200)throw Error('Incorrect baud rate');},
                        close:async()=>{window.portClosed=true;clearInterval(window.heartbeat);},
                        readable:new ReadableStream({start(c){window.fakeBytes=s=>c.enqueue(new TextEncoder().encode(s));}}),
                        writable:new WritableStream({write(chunk){writes.push(new TextDecoder().decode(chunk));}})
                    };
                }
            }});
            window.fakeAck=()=>fakeBytes(writes.at(-1).replace(/^J1 /,'J1 ACK '));
        """)
        def shot(name):
            if screenshots:
                page.screenshot(path=str(Path(screenshots)/(name+".png")))
        def send(command):
            page.locator("#command-input").fill(command)
            page.locator("#command-form button[type=submit]").click()
        def login(name):
            page.locator("#operator-name").fill(name)
            page.locator("#operator-pin").fill(password)
            page.locator("#login-submit").click()
            expect(page.locator("#terminal")).to_contain_text("How can I help?", timeout=30000)
        try:
            page.goto(origin+"/", wait_until="load")
            expect(page.locator("#login-overlay")).to_be_visible()
            shot("login")
            login("accept-owner")
            expect(page.locator("#agenda-list")).to_contain_text("Synthetic acceptance task")
            send("Xatırlat sabah saat 09:00 sənədləri yoxla")
            expect(page.locator("#reminder-title")).to_have_value("sənədləri yoxla")
            assert page.locator("#reminder-date").input_value().endswith("T09:00")
            page.locator('[data-close-dialog="reminder-editor"]').click()
            send("Remind me in 30 minutes to review the design")
            expect(page.locator("#reminder-title")).to_have_value("review the design")
            page.locator("#reminder-save").click()
            expect(page.locator("#agenda-list")).to_contain_text("review the design")
            page.locator(".j-task-title",has_text="review the design").click()
            page.locator("#reminder-title").fill("Review the circuit design")
            page.locator("#reminder-save").click()
            expect(page.locator("#agenda-list")).to_contain_text("Review the circuit design")
            send("/today")
            expect(page.locator("#terminal")).to_contain_text("Review the circuit design")
            shot("workspace")
            send("/find circuit")
            expect(page.locator("#workspace-hits")).to_contain_text("Review the circuit design")
            shot("search")
            page.keyboard.press("Escape")
            expect(page.locator("#workspace-search")).not_to_be_visible()
            send("/plan Circuit review\nCheck layout\n! Confirm measurements")
            expect(page.locator("#plan-steps")).to_have_value("- | Check layout\n1 | ! Confirm measurements")
            page.locator("#plan-create").click()
            expect(page.locator("#plan-detail")).to_contain_text("Circuit review")
            page.keyboard.press("Escape")
            page.locator('button[aria-label="Complete Review the circuit design"]').click()
            expect(page.locator("#agenda-count")).to_contain_text("1 pending")
            page.locator("#open-electronics").click()
            page.locator("#bench-sources summary").first.click()
            page.locator("#bench-source-list button").first.click()
            expect(page.locator("#bench-reference")).to_have_value("ESP32-C3 · chip datasheet https://documentation.espressif.com/esp32-c3_datasheet_en.pdf")
            expect(page.locator("#electronics-board-confirmed")).not_to_be_checked()
            expect(page.locator("#bench-status")).to_contain_text("0 of 50")
            page.locator("#electronics-board").select_option("c3")
            page.locator("#electronics-board-confirmed").check()
            page.locator("#bench-label").fill("Test board")
            page.locator("#bench-reference").fill("Reference 1")
            page.locator("#bench-save").click()
            expect(page.locator("#bench-list")).to_contain_text("Test board")
            page.locator("#bench-list summary").click()
            page.once("dialog",lambda dialog:dialog.accept())
            page.get_by_role("button", name="Load as unconfirmed").click()
            expect(page.locator("#electronics-board-confirmed")).not_to_be_checked()
            expect(page.locator("#electronics-serial")).to_be_disabled()
            page.keyboard.press("Escape")
            # Local planning must remain isolated from voice, cloud and hardware APIs.
            send("/parts")
            planner = page.locator("#parts-planner")
            expect(planner).to_be_visible()
            expect(page.locator("#parts-count")).to_have_text("0")
            page.locator("#parts-add").click()
            page.locator("#part-name").fill("Rover motor")
            page.locator("#part-stock").fill("3")
            page.locator("#part-location").fill("Rack A")
            page.locator("#part-reference").fill("Motor drawing 5")
            page.locator("#save-part").click()
            expect(page.locator("#parts-results")).to_contain_text("Rover motor")
            page.locator("#parts-close").click()
            send("/build Rover")
            expect(page.locator("#build-name")).to_have_value("Rover")
            page.locator("#build-copies").fill("2")
            page.locator("#build-lines input").fill("2")
            expect(page.locator("#build-preview")).to_contain_text("Missing 1 × Rover motor")
            shot("batch")
            page.locator("#save-build").click()
            expect(page.locator("#parts-results")).to_contain_text("1 short")
            page.locator("#parts-results").get_by_role("button", name="Draft plan").click()
            expect(page.locator("#plan-goal")).to_have_value("Rover")
            assert "Source 1 × Rover motor" in page.locator("#plan-steps").input_value()
            page.keyboard.press("Escape")
            send("What parts am I missing?")
            expect(page.locator("#parts-results")).to_contain_text("3 on hand · 4 planned")
            with page.expect_download() as downloaded:
                page.locator("#parts-export").click()
            assert '"Rover motor","3","4","1"' in downloaded.value.path().read_text(encoding="utf-8-sig")
            page.locator("#parts-results").get_by_role("button", name="Set reminder").click()
            expect(page.locator("#reminder-title")).to_have_value("Source 1 × Rover motor")
            page.keyboard.press("Escape")
            send("Jarvis, brief me on Rover")
            expect(page.locator("#terminal")).to_contain_text("Project briefing · Rover")
            expect(page.locator("#terminal")).to_contain_text("short for this batch")
            expect(page.locator("#terminal")).to_contain_text("Missing 1 × Rover motor")
            shot("briefing")
            send("Remind me about this tomorrow at 9 am")
            expect(page.locator("#reminder-title")).to_have_value("Follow up on Rover")
            assert page.locator("#reminder-date").input_value().endswith("T09:00")
            page.keyboard.press("Escape")
            send("Show sources")
            expect(page.locator("#workspace-hits")).to_contain_text("Motor drawing 5")
            page.keyboard.press("Escape")
            # No real microphone, provider or USB port is requested by this test.
            send("/voice")
            expect(page.locator("#voice-room")).to_be_visible()
            assert page.evaluate("window.captures===0")
            page.locator("#voice-session").click()
            expect(page.locator("#voice-phase")).to_have_text("Listening")
            page.evaluate("fakePhrase('Brief me on Rover.')")
            expect(page.locator("#voice-answer")).to_contain_text('Rover motor')
            expect(page.locator("#voice-phase")).to_have_text("Speaking")
            assert page.evaluate("captures===1 && localCapture")
            page.evaluate("speechSynthesis.last.onend()")
            expect(page.locator("#voice-phase")).to_have_text("Listening")
            page.evaluate("fakePhrase('Show sources')")
            expect(page.locator("#voice-answer")).to_contain_text('Rover motor')
            page.locator("#voice-interrupt").click()
            expect(page.locator("#voice-phase")).to_have_text("Listening")
            page.locator("#voice-stop").click()
            page.evaluate("fakePhrase('Light cyan')")
            expect(page.locator("#voice-review")).to_be_hidden()
            page.locator("#voice-mute").click()
            page.locator("#voice-text").fill("Remind me in 5 minutes to check the light")
            page.locator("#voice-ask").click()
            page.locator("#voice-review").click()
            expect(page.locator("#reminder-title")).to_have_value("check the light")
            page.keyboard.press("Escape")
            page.keyboard.press("Alt+v")
            page.locator("#voice-mute").click()
            page.locator("#voice-text").fill("What parts am I missing?")
            page.locator("#voice-ask").click()
            expect(page.locator("#voice-answer")).to_contain_text("1 short")
            # Exercise the local model contract with no model server or provider access.
            questions=[]
            def mock_model(route):
                if route.request.method=="GET":
                    route.fulfill(json={"ok":True,"inventory":{"local_only_confirmed":True,"models":[{"name":"test:small"}]}})
                else:
                    questions.append(route.request.post_data_json)
                    route.fulfill(json={"ok":True,"result":{"answer":"Light cyan"}})
            page.route(origin+"/api/offline",mock_model)
            page.locator("#voice-room summary").click()
            page.locator("#voice-discover").click()
            page.locator("#voice-model").select_option("test:small")
            for question in ("Explain a resistor","Why does that matter"):
                page.locator("#voice-text").fill(question)
                page.locator("#voice-ask").click()
                expect(page.locator("#voice-ask")).to_be_enabled()
                expect(page.locator("#voice-answer")).to_have_text("Light cyan")
                expect(page.locator("#voice-review")).to_be_hidden()
            assert questions[1]["mode"]=="chat" and "Explain a resistor" in questions[1]["question"]
            page.unroute(origin+"/api/offline",mock_model)
            page.locator("#voice-room summary").click()
            page.locator("#voice-text").fill("Light amber")
            page.locator("#voice-ask").click()
            shot("voice")
            page.locator("#voice-review").click()
            expect(page.locator("#usb-color")).to_have_value("AMBER")
            expect(page.locator("#usb-send")).to_be_disabled()
            page.locator("#usb-sim").click()
            page.locator("#usb-ping").click()
            page.locator("#usb-send").click()
            expect(page.locator("#usb-led")).to_have_text("On")
            shot("bench")
            expect(page.locator("#usb-led")).to_have_text("Off")
            expect(page.locator("#usb-observed")).to_be_disabled()
            with page.expect_download() as downloaded:
                page.locator("#usb-export").click()
            simulated=json.loads(downloaded.value.path().read_text())
            assert simulated["source"]=="simulator" and simulated["pulse"]["returnedAt"]
            assert simulated["pulse"]["observedAt"] is None
            page.locator("#usb-disconnect").click()
            page.keyboard.press("Escape")
            send("/bench")
            page.locator("#usb-setup summary").click()
            expect(page.locator("#usb-access")).to_contain_text("USB available")
            assert page.evaluate("!ports && !writes.length")
            expect(page.locator("#usb-connect")).to_be_disabled()
            page.locator("#usb-check").check()
            page.locator("#usb-connect").click()
            expect(page.locator("#usb-status")).to_contain_text("Port open")
            expect(page.locator("#usb-ping")).to_be_disabled()
            page.evaluate(r'''() => {
                let ms=0;
                const sample=()=>fakeBytes('J1 C3M1 '+(ms+=500)+' 11200 0\n');
                sample();window.heartbeat=setInterval(sample,500);
            }''')
            page.locator("#usb-ping").click()
            page.wait_for_function("writes.length===1")
            page.evaluate("fakeBytes('J1 ACK 11223344 PING\\n')")
            expect(page.locator("#usb-send")).to_be_disabled()
            page.evaluate("fakeAck()")
            expect(page.locator("#usb-send")).to_be_enabled()
            page.locator("#usb-voice").click()
            page.locator("#voice-mute").click()
            page.locator("#voice-text").fill("Board status")
            page.locator("#voice-ask").click()
            expect(page.locator("#voice-answer")).to_contain_text("Ping acknowledged")
            page.keyboard.press("Escape")
            page.locator("#usb-send").click()
            expect(page.locator("#usb-confirm")).to_be_visible()
            assert page.evaluate("writes.length===1")
            page.locator("#usb-confirm").click()
            page.wait_for_function("writes.length===2")
            page.evaluate("clearInterval(heartbeat);fakeAck();fakeBytes('J1 C3M1 100000 11200 1\\nJ1 C3M1 103000 11200 0\\n')")
            page.locator("#usb-observed").check()
            assert page.evaluate("ports===1 && writes[1].endsWith(' CYAN\\n')")
            with page.expect_download() as downloaded:
                page.locator("#usb-export").click()
            record=json.loads(downloaded.value.path().read_text())
            assert record["source"]=="usb" and record["pulse"]["observedAt"]
            page.keyboard.press("Escape")
            page.wait_for_function("portClosed")
            page.set_viewport_size({"width":320,"height":640})
            for command, panel in [("/bench","#usb-bench"),("/voice","#voice-room")]:
                send(command)
                expect(page.locator(panel)).to_be_visible()
                assert page.locator(panel+" .dialog-body").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
                shot(panel[1:]+"-mobile")
                page.keyboard.press("Escape")
            page.set_viewport_size({"width":1440,"height":900})
            page.set_viewport_size({"width":320,"height":640})
            send("/parts motor")
            expect(page.locator("#parts-results")).to_contain_text("Rack A")
            assert planner.evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            assert page.locator("#parts-body").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            shot("parts-mobile")
            page.locator("#parts-results").get_by_role("button", name="Edit").click()
            page.locator("#part-stock").fill("4")
            page.locator("#save-part").click()
            expect(page.locator("#missing-count")).to_have_text("0")
            page.keyboard.press("Escape")
            page.set_viewport_size({"width":390,"height":844})
            shot("mobile")
            page.locator('#j-shortcuts [data-intent="remind"]').click()
            expect(page.locator("#reminder-editor")).to_be_visible()
            assert page.locator("#reminder-editor").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            page.keyboard.press("Escape")
            with page.expect_navigation(wait_until="load"):
                page.locator("#logout-btn").click()
            expect(page.locator("#login-overlay")).to_be_visible()
            login("accept-guest")
            send("/bench")
            expect(page.locator("#usb-bench")).not_to_be_visible()
            send("/parts")
            expect(planner).not_to_be_visible()
            send("/brief Rover")
            expect(page.locator("#terminal")).to_contain_text("No matching records")
            assert "Rover motor" not in page.locator("#terminal").inner_text()
            page.keyboard.press("Control+k")
            page.locator("#workspace-keywords").fill("circuit")
            page.locator("#workspace-query button[type=submit]").click()
            expect(page.locator("#workspace-hint")).to_contain_text("No matches")
            assert not page.locator("#workspace-hits").inner_text()
            assert not any('/api/command' in url or '/api/chat/stream' in url or not url.startswith(origin+'/') for url in calls)
            assert not errors, errors
            print("Authenticated command center acceptance passed.",flush=True)
        except Exception:
            shot("failure")
            print(errors, page.locator("body").inner_text()[:1000],flush=True)
            raise
        finally:
            browser.close()
