# 异步调用配置（FC3）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

为单个函数配置异步调用行为（异步任务模式、事件存活时间、重试、成功/失败目标）时用 `ALIYUN::FC3::AsyncInvokeConfig`，按 `FunctionName` 附着到同栈新建或已有函数，不改动 Function 资源本身。仅在业务要求异步能力时声明。

## 字段约束（官方属性表）

属性全在 `Properties` 顶层：没有 `AsyncConfig` 包装对象，不要按 FC API 请求体嵌套；异步任务开关是 `AsyncTask`（Boolean），不要写成 `StatefulInvocation`（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)）。

- `FunctionName`（String）：唯一必填项。
- `MaxAsyncEventAgeInSeconds`（Integer，可选）：1~604800 秒；[ROS CDK 参考](https://cdk.alibabacloud.com/csharp/ROS-CDK-fc3/Structs/AsyncInvokeConfigProps/)标注默认 86400。
- `MaxAsyncRetryAttempts`（Integer，可选）：CDK 与 [FC API 参考](https://www.alibabacloud.com/help/en/functioncompute/api-fc-2023-03-30-struct-putasyncinvokeconfiginput)标注 0~8、未配置默认 3；中文官方 Schema 未列范围，需要精确边界时以目标官方 Schema 为准。
- `DestinationConfig`（Map，可选）：`OnSuccess`/`OnFailure` 各为 Map，一旦声明则各自内部的 `Destination`（String，目标资源描述符）必填。目标串格式与可用目标服务以 FC 异步调用官方文档为准，不要凭猜测拼写；官方示例参数元数据中的 `MaxLength: 512` 只是示例约束，不是资源属性限制。
- 官方 ROS 属性表没有版本/别名（Qualifier）字段，不要凭 FC API `PutAsyncInvokeConfig` 参数推断 ROS 层级；确有按版本配置需求先查官方 Schema。

## 更新与输出

官方属性表将全部属性标注为不允许更新，变更前不要假设可原地更新，栈更新实际行为以官方 Schema 与 ROS 栈更新行为为准。`Fn::GetAtt` 返回值为无：不能对本资源写输出取值（包括取 `FunctionName`），需要函数标识时 `Ref` 入参或对已声明 Function 资源取 `FunctionName`/`FunctionId`/`ARN`。

## 依赖与易错边界

`FunctionName` 用 `Fn::GetAtt` 引用同栈函数时 ROS 自动解析依赖；来自参数或字面量时须自行确保函数已存在或显式声明依赖。同一函数的多个配置资源应使用一致的 `FunctionName` 引用。可选属性不主动补默认值。

最短局部片段（占位符；复用栈外函数时 `FunctionName` 改为 `Ref` 参数）：

```json
{
  "Type": "ALIYUN::FC3::AsyncInvokeConfig",
  "Properties": {
    "FunctionName": {"Fn::GetAtt": ["<函数资源逻辑ID>", "FunctionName"]},
    "AsyncTask": true,
    "DestinationConfig": {"OnFailure": {"Destination": "<目标资源描述符>"}}
  }
}
```
