# 预留实例配置（消除冷启动）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

让固定数量实例常驻以消除冷启动、或配置定时/指标追踪弹性策略时用预留配置。先分清体系：FC3 用 `ALIYUN::FC3::ProvisionConfig`，旧版 FC 2.0 用 `ALIYUN::FC::ProvisionConfig`，两者字段不可混用；业务明确指定旧版类型时照用，不要因“FC3 模板只用 `ALIYUN::FC3::*`”而改类型。预留并发额度（不是实例数）属 `ConcurrencyConfig`，见[预留并发配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)。

## ALIYUN::FC3::ProvisionConfig

用 `FunctionName`（String，必填）定位函数：同栈新建用 `Fn::GetAtt`，已有函数用参数 `Ref`；FC3 没有 Service 层级，不使用 `ServiceName`。必填 `DefaultTarget`（Number，取值 0~299）：没有定时或指标追踪策略生效时的默认预留实例个数。可选 `Qualifier`（指定函数别名）、`AlwaysAllocateCPU`/`AlwaysAllocateGPU`（Boolean，默认 true，是否始终分配 CPU/GPU）、`ScheduledActions`（定时策略列表）与 `TargetTrackingPolicies`（指标追踪扩缩策略列表），两类策略各最多 100 项，子字段结构见[官方类型页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-provisionconfig)。

官方属性表将全部属性标注为不允许更新，变更前不要假设可原地更新。`Fn::GetAtt` 返回值为无：不能对本资源写输出取值，需要函数标识时 `Ref` 入参或对已声明 Function 资源取值。预留实例是否实际生效、配额与权限属账号侧事实，离线校验不能证明。

最短局部片段（占位符；复用栈外函数时 `FunctionName` 改为 `Ref` 参数）：

```json
{
  "Type": "ALIYUN::FC3::ProvisionConfig",
  "Properties": {
    "FunctionName": {"Fn::GetAtt": ["<函数资源逻辑ID>", "FunctionName"]},
    "DefaultTarget": {"Ref": "<预留实例数参数>"}
  }
}
```

## ALIYUN::FC::ProvisionConfig（旧版）

为旧版已有服务下的已有函数创建预留配置，通过 `ServiceName`+`FunctionName`+`Qualifier` 三者定位（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-provisionconfig#concept-2487597)）。四个属性全部必填、位于 `Properties` 顶层：

- `ServiceName`（String）：长度 1~128。
- `FunctionName`（String）：目标服务下的已有函数名。
- `Qualifier`（String）：预留配置作用的服务别名；别名是否存在需在目标账号核实。同栈创建别名时用 `ALIYUN::FC::Alias` 并取其 `AliasName` 输出，见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)。
- `Target`（Integer）：预留实例数量；官方摘要未列数值范围，配额需账号侧核实。由参数传入时声明 `Number` 参数并 `Ref`，调用方须传整数值，参数类型不替代资源属性约束。

服务、函数与别名须在部署时真实存在：已存在时名称由参数传入，同栈新建时用对应已声明资源的合法引用。其他可选属性未在离线摘要覆盖，使用前查官方类型页，不得凭 FC API/SDK 参数名推断层级。

`Fn::GetAtt` 返回值完整列表：`FunctionName`、`Qualifier`、`Resource`、`ServiceName`、`Target`。`ServiceName` 是本资源合法输出属性，可用于输出回填；只需要传入的服务名本身时也可 `Ref` 入参，两者来源不同。`Resource` 内部语义未在摘要展开，需要时查官方类型页。这些输出不得套用到 FC3 预留配置、Service 或数据源上。预留实例是否实际生效、权限与配额属账号侧事实，离线校验不能证明。
