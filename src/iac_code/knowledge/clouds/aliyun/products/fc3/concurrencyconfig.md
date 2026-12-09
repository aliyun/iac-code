# ALIYUN::FC3::ConcurrencyConfig（FC3 并发配置）

返回主参考：[函数计算 FC 3.0（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。通用模板规则（逻辑 ID 逐字保留、`Ref` 与 `Fn::GetAtt` 的合法目标、最小属性补充）见主参考。

## 用途与适用条件

`ALIYUN::FC3::ConcurrencyConfig` 为单个函数设置预留并发。预留并发是函数预留的账号并发的一部分，其他函数不可以使用这部分并发；预留并发包括预留实例和按量实例的总并发。资源通过 `FunctionName` 附着到已有函数，与 `ALIYUN::FC3::Function` 生命周期独立。仅当用户要求并发预留时声明本资源。

易错差异：`ReservedConcurrency` 是函数级预留的账号并发额度，与 `ALIYUN::FC3::Function` 的 `InstanceConcurrency`（单个实例可同时处理的请求数）不是同一概念；预留实例的数量管理属于 `ALIYUN::FC3::ProvisionConfig`，也不要混用。

## 属性与输入约束（官方属性表）

| 属性（Properties 下） | 类型 | 必须 | 允许更新 | 说明 |
|---|---|---|---|---|
| `FunctionName` | String | 是 | 否 | 函数名称 |
| `ReservedConcurrency` | Integer | 是 | 否 | 预留并发值 |

数值范围：资源 schema 的约束列未给出数值范围。官方示例在参数元数据中对 `ReservedConcurrency` 设置 `MaxValue: 300`，这是示例参数约束，不是产品全局上限；不要把示例值推广为限制，账号可用并发配额需在目标账号核实。

更新行为：官方属性表将两个属性均标注为不允许更新；变更配置前不要假设可以原地更新，栈更新时的实际行为以官方 Schema 与 ROS 栈更新行为为准。

## 可引用输出

`Fn::GetAtt` 返回值：无。不能对本资源使用 `Fn::GetAtt`。需要在 Outputs 中输出函数标识时，`Ref` 传入的参数，或对已声明的 `ALIYUN::FC3::Function` 使用 `Fn::GetAtt` 获取 `FunctionName`、`FunctionId` 或 `ARN`。

## 最小使用场景

为已有函数预留并发，保障其并发额度不被其他函数占用：声明 `ConcurrencyConfig`，`FunctionName` 指向目标函数，`ReservedConcurrency` 为预留值（Integer）。取值由业务需求与账号配额决定，不要照抄示例值。`FunctionName` 用 `Fn::GetAtt` 引用同栈函数的 `FunctionName` 时，ROS 按引用解析依赖；函数名来自参数或字面量时，需自行确保目标函数已存在或显式声明依赖。

同栈函数的资源片段（占位符，非完整模板）。关联栈外函数时，用 `Ref` 引用调用方传入的函数名称参数。

```json
{
  "Type": "ALIYUN::FC3::ConcurrencyConfig",
  "Properties": {
    "FunctionName": { "Fn::GetAtt": ["<函数资源逻辑ID>", "FunctionName"] },
    "ReservedConcurrency": { "Ref": "<并发参数名>" }
  }
}
```

## 校验要点

- `FunctionName` 与 `ReservedConcurrency` 均必填；`ReservedConcurrency` 为 Integer。
- 用户指定的逻辑 ID 与引用目标逐字保留。
- 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。
- 不要对本资源写 `Fn::GetAtt` 输出；不要把示例的 `MaxValue: 300` 当作资源约束。

## 官方来源

- [ALIYUN::FC3::ConcurrencyConfig 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)
- [ALIYUN::FC3::Function 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)
- [ROS CDK ConcurrencyConfig（由资源 Schema 生成）](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Constructs/ConcurrencyConfig/)
