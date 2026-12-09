# ALIYUN::FC3::AsyncInvokeConfig（FC3 异步调用配置）

返回主参考：[函数计算 FC 3.0（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。通用模板规则（逻辑 ID 逐字保留、`Ref` 与 `Fn::GetAtt` 的合法目标、最小属性补充）见主参考。

## 用途与适用条件

`ALIYUN::FC3::AsyncInvokeConfig` 为单个函数设置异步调用行为：是否开启异步任务模式、事件最大存活时间、重试次数，以及成功/失败回调目标。资源通过 `FunctionName` 附着到已有函数，与 `ALIYUN::FC3::Function` 生命周期独立；目标函数可以是同栈新建函数或外部已有函数。仅当用户要求异步调用相关能力时才声明本资源，不主动补齐可选属性。

官方属性均位于资源 `Properties` 顶层：没有名为 `AsyncConfig` 的包装对象，不要按 FC API 请求体结构嵌套；异步任务开关的属性名是 `AsyncTask`，不要写成 `StatefulInvocation`。

## 属性与输入约束（官方属性表）

| 属性（Properties 下） | 类型 | 必须 | 允许更新 | 约束 |
|---|---|---|---|---|
| `FunctionName` | String | 是 | 否 | 函数名称 |
| `AsyncTask` | Boolean | 否 | 否 | 是否开启异步任务 |
| `DestinationConfig` | Map | 否 | 否 | 目标配置，嵌套结构见下 |
| `MaxAsyncEventAgeInSeconds` | Integer | 否 | 否 | 事件最大存活时间，范围 1~604800（秒）；ROS CDK 参考标注默认 86400 |
| `MaxAsyncRetryAttempts` | Integer | 否 | 否 | 异步调用失败后的最大重试次数；ROS CDK 与 FC API 参考标注取值 0~8、未配置时默认 3，中文官方 Schema 属性表未列范围，需要精确边界时以目标官方 Schema 为准 |

`DestinationConfig` 嵌套结构（完整路径从 `Properties` 起）：

- `Properties.DestinationConfig.OnSuccess`（Map）：内含 `Destination`（String，该对象内必填），成功回调的目标资源描述符。
- `Properties.DestinationConfig.OnFailure`（Map）：内含 `Destination`（String，该对象内必填），失败回调的目标资源描述符。
- `OnSuccess`、`OnFailure` 本身可选；一旦声明，`Destination` 必填。官方示例在参数元数据中对 `Destination` 设置 `MaxLength: 512`，这是示例参数约束，资源属性表的约束列未列长度限制。
- 目标描述符的具体格式与可用目标服务以 FC 异步调用官方文档为准，本页未转录其细节；不要凭猜测拼写目标串。

官方 ROS 属性表未提供版本/别名（Qualifier）字段；不要凭 FC API 的 `PutAsyncInvokeConfig` 参数推断 ROS 层级，确有按版本配置的需求时先查目标官方 Schema。

更新行为：官方属性表将全部属性标注为不允许更新；变更配置前不要假设可以原地更新，栈更新时的实际行为以官方 Schema 与 ROS 栈更新行为为准。

## 可引用输出

`Fn::GetAtt` 返回值：无。不能对本资源使用 `Fn::GetAtt`（包括取 `FunctionName`）。需要在 Outputs 中输出函数标识时，`Ref` 传入的参数，或对已声明的 `ALIYUN::FC3::Function` 使用 `Fn::GetAtt` 获取 `FunctionName`、`FunctionId` 或 `ARN`。

## 最小使用场景

为已有函数开启异步任务模式：仅 `FunctionName` 必填；需要任务模式时设置 `AsyncTask: true`。`FunctionName` 用 `Fn::GetAtt` 引用同栈函数的 `FunctionName` 时，ROS 按引用解析依赖；函数名来自参数或字面量时，需自行确保目标函数已存在或显式声明依赖。

同栈函数的资源片段（占位符，非完整模板）。关联栈外函数时，用 `Ref` 引用调用方传入的函数名称参数。

```json
{
  "Type": "ALIYUN::FC3::AsyncInvokeConfig",
  "Properties": {
    "FunctionName": { "Fn::GetAtt": ["<函数资源逻辑ID>", "FunctionName"] },
    "AsyncTask": true
  }
}
```

需要失败回调时，把下面的字段追加到资源 `Properties`：

```json
{
  "DestinationConfig": {
    "OnFailure": { "Destination": "<目标资源描述符>" }
  }
}
```

需要限制事件存活时间时追加 `MaxAsyncEventAgeInSeconds`（1~604800 的整数）；需要控制重试次数时追加 `MaxAsyncRetryAttempts`（整数）。

## 校验要点

- `FunctionName` 必填；用户指定的逻辑 ID 与引用目标逐字保留。
- `MaxAsyncEventAgeInSeconds` 若写入，必须在 1~604800 范围内。
- `OnSuccess`/`OnFailure` 若声明，各自必须包含 `Destination`。
- 仅补充用户要求、必填或条件必填的属性；`AsyncTask`、`DestinationConfig`、重试与存活时间均为可选，不主动补默认值。
- 不要对本资源写 `Fn::GetAtt` 输出。

## 官方来源

- [ALIYUN::FC3::AsyncInvokeConfig 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)
- [ALIYUN::FC3::Function 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)
- [ROS CDK AsyncInvokeConfigProps（默认值与取值范围）](https://cdk.alibabacloud.com/csharp/ROS-CDK-fc3/Structs/AsyncInvokeConfigProps/)
- [FC PutAsyncInvokeConfigInput（异步调用的取值与默认值）](https://www.alibabacloud.com/help/en/functioncompute/api-fc-2023-03-30-struct-putasyncinvokeconfiginput)
