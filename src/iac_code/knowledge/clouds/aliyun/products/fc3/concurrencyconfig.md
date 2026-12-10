# 预留并发配置（FC3）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

为核心函数预留账号并发额度、防止被其他函数挤占时用 `ALIYUN::FC3::ConcurrencyConfig`，按 `FunctionName` 附着到同栈新建或已有函数。预留并发占用账号并发的一部分，其他函数不可使用；它包括预留实例和按量实例的总并发（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)）。

## 字段约束与易混概念

- `FunctionName`（String）与 `ReservedConcurrency`（Integer）均必填，官方属性表将两者标注为不允许更新；变更前不要假设可原地更新。
- 资源 Schema 未给出数值范围；官方示例参数元数据中的 `MaxValue: 300` 只是示例约束，不是产品全局上限，账号可用并发配额需在目标账号核实。
- 易混：`ReservedConcurrency` 是函数级预留的账号并发额度；`ALIYUN::FC3::Function` 的 `InstanceConcurrency` 是单实例可同时处理的请求数；预留实例数量管理属 `ALIYUN::FC3::ProvisionConfig`（见[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md)），三者不要混用。

## 输出与依赖

`Fn::GetAtt` 返回值为无，不能对本资源写输出取值；需要函数标识时 `Ref` 入参或对已声明 Function 资源取 `FunctionName`/`FunctionId`/`ARN`。`FunctionName` 用 `Fn::GetAtt` 引用同栈函数时 ROS 自动解析依赖；来自参数或字面量时须确保函数已存在。

最短局部片段（占位符；复用栈外函数时 `FunctionName` 改为 `Ref` 参数）：

```json
{
  "Type": "ALIYUN::FC3::ConcurrencyConfig",
  "Properties": {
    "FunctionName": {"Fn::GetAtt": ["<函数资源逻辑ID>", "FunctionName"]},
    "ReservedConcurrency": {"Ref": "<并发额度参数>"}
  }
}
```
