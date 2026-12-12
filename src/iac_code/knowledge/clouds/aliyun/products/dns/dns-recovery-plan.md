# 容灾预案预先登记

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `ALIYUN::DNS::RecoveryPlan`，官方用途是新增容灾预案：把业务已确认的 GTM 故障地址池在模板中预先登记为预案、纳入资源栈管理，而不是部署后再手工登记。完整属性表、列表项结构与执行语义以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-recoveryplan) 为准。

## 何时采用

- 业务已确认故障地址池，需要在模板中预先新增容灾预案、而不是事后手工登记时，声明 `ALIYUN::DNS::RecoveryPlan`。
- 与访问策略故障转移池的场景边界：`ALIYUN::DNS::AccessStrategy` 的 `FailoverAddrPool` 是访问策略内的可选故障转移池配置，服务于默认池不可用时的切换，见[全局流量管理地址池与访问策略](knowledge://clouds/aliyun/products/dns/dns-gtm-traffic-management.md)；本资源是单独登记的一份容灾预案。两者不是同一配置的两种写法，按业务需要的是策略内切换配置还是预案登记来选择，不能互相替代或套用属性名。
- 官方 ROS 文档对本类型的用途表述仅为“新增容灾预案”，未描述预案的执行、演练、触发或切流语义；创建成功只代表预案已登记，不代表已执行容灾切换，解析行为是否变化以 GTM 实际状态为准。执行语义查询官方 GTM 容灾文档与资源 schema，不在模板侧臆造。
- 只添加普通解析记录，或只需要地址池负载均衡与访问策略调度时，声明对应资源即可，不需要本资源。

## 前提与约束

- 环境前提：故障地址池已存在并经业务确认。本资源不创建地址池，也不创建 GTM 实例，官方摘录未描述创建时对地址池状态的校验；地址池的创建与依赖见[全局流量管理地址池与访问策略](knowledge://clouds/aliyun/products/dns/dns-gtm-traffic-management.md)。
- `FaultAddrPool`（List）与 `Name`（String）必填且允许更新：更换故障地址池、调整预案名称可通过更新栈原地完成，不必重建资源。
- 官方 GetResourceType 属性摘要将 `FaultAddrPool` 描述为已有 GTM 故障地址池 ID 的字符串列表；列表项更细的结构以及预案与 GTM 实例的关联方式官方摘录未列出，需要额外字段时以官方资源 schema 为准，不要臆造 `InstanceId` 等未列属性。
- `Name` 最长 128 字节；`Remark`（String，可选，允许更新）最长 256 字节；官方对 `FaultAddrPool`、`Name`、`Remark` 逐一要求属性值使用 UTF-8 编码。上限按字节而非字符数计算，中文等多字节字符会更快耗尽额度，长名称与备注先按编码后字节数核对。
- `Lang`（String）可选、不允许更新，表示请求的语言；需要时在创建阶段确定，不能靠更新栈修改。官方摘录未列出允许值，先查目标 schema。
- 除上述四个属性外，官方摘录未列出其他配置项；不要为“关联实例”“执行预案”补写未核实属性或开关，条件必填与嵌套结构存疑时先查询官方资源定义。

## 输出引用

- 官方返回值仅 `RecoveryPlanId`（容灾预案 ID），用 `Fn::GetAtt` 引用，最短局部片段：`{"Fn::GetAtt": ["<RecoveryPlan 资源逻辑 ID>", "RecoveryPlanId"]}`，逻辑 ID 以实际模板为准。
- 下游需要预案 ID 时经该输出引用，把依赖留在模板内；不要按资源类型名臆造 `Id`、`PlanId`、`RecoveryPlanName` 等未列出的输出属性，也不要用预案名称代替 ID，需要其他返回值时先查官方资源 schema。

依据：[ALIYUN::DNS::RecoveryPlan](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-recoveryplan)。
