# 查询并复用已有 NLB 实例

返回 [NLB 配置要点](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 已有 NLB 实例，模板只需要读取归属 VPC、域名、可用区映射或状态等属性时，使用 `DATASOURCE::NLB::LoadBalancer`，不要为读取属性重建或变更实例。
- 需要创建新实例、修改实例属性或管理服务器组与监听时，分别使用 `ALIYUN::NLB::LoadBalancer`、`ALIYUN::NLB::ServerGroup`、`ALIYUN::NLB::Listener`。

## 查询方式

- 按实例 ID 查询时，在资源 `Properties` 中填写 `LoadBalancerId`；该属性在资源定义中为可选，可引用调用方提供的 `String` 参数。其他查询模式的条件必填项以官方资源文档为准，不要据字段名推断。
- `RefreshOptions` 控制栈更新时数据源的刷新策略，公开定义的可选值包括 `Always` 与 `Never`；需要稳定或最新数据时显式选择。
- 常用输出包括 `LoadBalancerId`、`VpcId`、`DNSName`、`AddressType`、`AddressIpVersion`、`ZoneMappings`、`LoadBalancerStatus` 与 `Cps`，可在模板中通过 `Fn::GetAtt` 读取；完整输出列表以官方资源文档为准。

## 复用决策

| 业务目标 | 推荐做法 | 依赖与风险 |
| --- | --- | --- |
| 全新交付，栈删除时可随栈清理 | 同栈创建 LoadBalancer、ServerGroup、Listener | 三者保持网络边界一致，监听引用同栈资源 ID |
| 复用既有 NLB，只新增监听或后端组 | 参数或数据源输出传入 `LoadBalancerId` | 实例状态、VPC 与配额需在真实环境确认 |
| 只读取既有实例属性 | `DATASOURCE::NLB::LoadBalancer` | 不创建实例；可用输出以数据源文档为准 |
| 复用网络、证书或后端组 | 参数化 ID，不写死真实值 | 依赖调用方提供有效 ID；模板层不验证库存或证书 |

## 易错边界

- 数据源资源只读，不创建、不修改实例；把它当管理资源使用会得到错误结构。
- `LoadBalancerId` 为可选不等于所有查询模式都可省略；条件必填项未确认时先查官方资源文档。
- 栈更新时的刷新行为会影响读取到的新旧数据；未显式选择 `RefreshOptions` 时不要假设刷新语义。
- 复用输出判断新增资源边界时，先核对实例状态与 VPC 归属，不在模板层推断库存或运行时健康。

## 官方入口

- [ROS DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)
