import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
import sys

# [검수] numpy 설치 여부 확인 및 예외 처리
# ...existing code...
try:
    import numpy as np
except ImportError:
    print("[Error] 'numpy' 라이브러리가 설치되어 있지 않습니다.")
    print("터미널에 'pip install numpy'를 입력하여 설치해주세요.")
    sys.exit(1)
# ...existing code...

# ---------- 유틸리티 (로깅 시스템) ----------
def status_log(text, t=0.01):
    """시스템 상태를 실시간으로 출력하는 UI 함수"""
    for c in text:
        sys.stdout.write(c)
        sys.stdout.flush()
        time.sleep(t)
    print()

def separator():
    print("=" * 60)

# ---------- AI 모델 클래스 (머신러닝 엔진) ----------
class NeuralEngine:
    def __init__(self):
        self.weights = None  # 가중치 (기울기 W)
        self.bias = None     # 편향 (절편 b)
        self.is_trained = False
        self.history = []    # 학습 과정에서의 오차(Loss) 기록

    def data_preprocessing(self, data_size=100, rng=None):
        """가상의 학습 데이터 세트 생성 (y = 2x + 1)"""
        status_log("[Data] raw 데이터 로드 및 전처리 수행 중...")
        # X: 0~1 사이의 랜덤값, y: 2X + 1 + 약간의 노이즈
        rng = np.random if rng is None else rng
        X = rng.random((data_size, 1))
        y = 2 * X + 1 + rng.standard_normal((data_size, 1)) * 0.05
        status_log(f"[Success] 전처리 완료: {data_size}개의 샘플 생성됨.")
        return X, y

    def train(self, X, y, epochs=100, lr=0.1, *, initial_weight=None, verbose=True):
        """선형 회귀 알고리즘: 경사하강법 기반 학습"""
        if verbose:
            status_log(f"[System] AI 모델 최적화 프로세스 개시 (Learning Rate: {lr}, Epochs: {epochs})")
        
        # 가중치와 편향 초기화
        self.weights = np.random.randn(1, 1) if initial_weight is None else np.array([[initial_weight]], dtype=float)
        self.bias = np.zeros(1)
        self.history = []

        try:
            for epoch in range(epochs):
                # 1. 예측 (Forward Propagation)
                prediction = np.dot(X, self.weights) + self.bias
                
                # 2. 오차 계산 (Mean Squared Error)
                loss = np.mean((prediction - y) ** 2)
                self.history.append(loss)

                # 3. 경사(Gradient) 계산 (역전파 미분 원리)
                error = prediction - y
                dw = np.dot(X.T, error) / len(X)
                db = np.mean(error)
                
                # 4. 가중치 업데이트
                self.weights -= lr * dw
                self.bias -= lr * db

                if verbose and (epoch + 1) % 20 == 0:
                    status_log(f"[Log] Iteration [{epoch+1}/{epochs}] - Current Loss: {loss:.6f}")
            
            self.is_trained = True
            if verbose:
                status_log("\n[Optimization] 모델 학습 완료. 최적 파라미터를 산출했습니다.")
        except Exception as e:
            status_log(f"[Critical Error] 학습 시퀀스 중단: {e}")

    def predict(self, input_val):
        """학습된 공식을 사용하여 새로운 값 예측"""
        if not self.is_trained:
            return None
        # y = Wx + b
        return (input_val * self.weights[0][0]) + self.bias[0]

SETTINGS_FILE = Path(__file__).with_name("AI.tuning.json")
MODEL_FILE = Path(__file__).with_name("AI.model.json")
LEARNING_RATES = (0.01, 0.1, 0.3)
EPOCH_COUNTS = (50, 100, 300)


def load_training_settings():
    try:
        settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        if not (isinstance(settings, dict) and set(settings) == {"lr", "epochs"}
                and settings["lr"] in LEARNING_RATES
                and type(settings["epochs"]) is int and settings["epochs"] in EPOCH_COUNTS):
            raise ValueError("지원하지 않는 튜닝 조합")
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        print(f"[경고] 튜닝 설정을 읽지 못해 기본값으로 시작합니다. ({error})")
        return {}
    return settings


def save_json(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_text(json.dumps(data, allow_nan=False) + "\n", encoding="utf-8")
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def save_model(model):
    save_json(MODEL_FILE, {
        "weight": float(model.weights[0, 0]),
        "bias": float(model.bias[0]),
        "history": model.history,
    })


def load_model():
    model = NeuralEngine()
    try:
        data = json.loads(MODEL_FILE.read_text(encoding="utf-8"))
        weight, bias, history = data["weight"], data["bias"], data["history"]
        if not isinstance(history, list) or not history:
            raise ValueError("학습 기록 누락")
        if not all(type(v) in (float, int) and math.isfinite(v)
                   for v in (weight, bias, *history)):
            raise ValueError("유효하지 않은 모델 값")
        model.weights = np.array([[weight]], dtype=float)
        model.bias = np.array([bias], dtype=float)
        model.history = history
        model.is_trained = True
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        print(f"[경고] 저장된 모델을 읽지 못해 미학습 상태로 시작합니다. ({error})")
    return model


def compare_training_settings():
    rng = np.random.default_rng(42)
    X, y = NeuralEngine().data_preprocessing(500, rng)
    # 독립적으로 생성한 샘플을 학습 300개, 검증 100개, 최종 평가 100개로 나눈다.
    X_train, X_val, X_test = np.split(X, [300, 400])
    y_train, y_val, y_test = np.split(y, [300, 400])
    initial_weight = rng.standard_normal()
    results = []
    print("학습률 | 반복 횟수 | 검증 RMSE (낮을수록 좋음)")
    for lr in LEARNING_RATES:
        for epochs in EPOCH_COUNTS:
            model = NeuralEngine()
            model.train(X_train, y_train, epochs, lr, initial_weight=initial_weight, verbose=False)
            if not model.is_trained:
                return
            rmse = np.sqrt(np.mean((model.predict(X_val) - y_val) ** 2))
            results.append((rmse, epochs, lr, model))
            print(f"{lr:6.2f} | {epochs:9d} | {rmse:.6f}")

    best_rmse, epochs, lr, best = min(results, key=lambda row: row[:3])
    test_rmse = np.sqrt(np.mean((best.predict(X_test) - y_test) ** 2))
    print(f"[튜닝] 학습률 {lr}, 반복 {epochs}회, 검증 RMSE {best_rmse:.6f}")
    print(f"[최종 평가] 별도 데이터 100개에서 RMSE {test_rmse:.6f}")
    return {"lr": lr, "epochs": epochs}


# ---------- 메인 컨트롤러 ----------
def main():
    ai = load_model()
    training_settings = load_training_settings()
    separator()
    status_log("NEXT-GEN AI CORE SYSTEM v1.2 ONLINE")
    
    while True:
        separator()
        # 실시간 상태 표시
        status_str = "YES" if ai.is_trained else "NO"
        last_loss = f"{ai.history[-1]:.6f}" if ai.history else "N/A"
        print(f" [Status] Trained: {status_str} | Last Loss: {last_loss}")
        print("\n[Main Menu]")
        print("1. 데이터 전처리 및 신경망 학습")
        print("2. 데이터 추론 (Inference)")
        print("3. 손실 곡선(Loss Curve) 분석")
        print("4. 시스템 초기화 (Reset)")
        print("5. 시스템 종료 (Terminate)")
        print("6. 학습률과 반복 횟수 비교 후 1번 학습에 적용")

        choice = input("\nCommand >>> ")

        if choice == "1":
            X, y = ai.data_preprocessing()
            trained = NeuralEngine()
            trained.train(X, y, **training_settings)
            if trained.is_trained:
                try:
                    save_model(trained)
                except (OSError, ValueError) as error:
                    print(f"[경고] 새 모델을 저장하지 못했습니다. ({error})")
                    continue
                ai = trained
                print("[저장] 학습 모델을 저장했습니다.")
        
        elif choice == "2":
            if not ai.is_trained:
                status_log("[Error] 모델이 학습되지 않았습니다. 1번 항목을 먼저 실행하십시오.")
                continue
            try:
                x_val = float(input("예측 대상 X값을 입력하십시오: "))
                if not np.isfinite(x_val):
                    raise ValueError
                y_pred = ai.predict(x_val)
                status_log(f"[Inference] 분석 결과: 입력 {x_val} 대비 예상 출력 {y_pred:.4f}")
            except ValueError:
                status_log("[Warning] 유효하지 않은 입력입니다. 수치를 입력하십시오.")

        elif choice == "3":
            if not ai.history:
                status_log("[Error] 분석 가능한 학습 데이터가 존재하지 않습니다.")
            else:
                separator()
                status_log("[Analysis] 학습 히스토리 보고서")
                status_log(f"- Initial Loss: {ai.history[0]:.6f}")
                status_log(f"- Final Loss: {ai.history[-1]:.6f}")
                improvement = (ai.history[0] - ai.history[-1]) / ai.history[0] * 100
                status_log(f"- Performance Improvement: {improvement:.2f}%")

        elif choice == "4":
            try:
                SETTINGS_FILE.unlink(missing_ok=True)
                training_settings.clear()
                MODEL_FILE.unlink(missing_ok=True)
            except OSError as error:
                print(f"[경고] 초기화를 완료하지 못했습니다. ({error})")
                continue
            ai = NeuralEngine()
            status_log("[System] 모든 파라미터가 초기화되었습니다.")

        elif choice == "6":
            best_settings = compare_training_settings()
            if best_settings is not None:
                try:
                    save_json(SETTINGS_FILE, best_settings)
                except OSError as error:
                    print(f"[경고] 튜닝 설정을 저장하지 못했습니다. ({error})")
                    continue
                training_settings = best_settings
                print("튜닝 설정을 저장했습니다. 다시 실행해도 1번 학습에 이 조합을 적용합니다.")

        elif choice == "5":
            status_log("[Shutdown] 프로세스를 종료합니다. 세션을 해제합니다.")
            break
        else:
            status_log("[Error] 유효하지 않은 명령입니다.")

if __name__ == "__main__":
    main()