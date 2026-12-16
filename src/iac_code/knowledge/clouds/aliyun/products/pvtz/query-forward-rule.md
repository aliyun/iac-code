# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

转发规则已存在（栈外、其他栈创建，或本栈先行创建），模板只需读取其属性——典型如取 `EndpointId` 供输出或其他资源引用。数据源只读，不创建、不修改规则；规则尚不存在时查询会失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。

按环境或开关决定是否执行查询时，用 ROS `Conditions` 控制：数据源资源与引用其结果的输出使用同一条件，避免未命中分支引用未创建的资源。条件的通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 依赖与输入

- `RuleId`（String）必填且是唯一查询条件，目标规则须已存在；schema 未提供其他过滤属性。以参数传入时，存在性由调用方保证。
- 查询本栈新建规则时：创建资源的输出列表不含 `RuleId`，其 `Ref` 返回值未核实，规则 ID 的获取方式见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“变更与删除”，先确认再写引用。
- `RefreshOptions`（String，可选）：资源栈更新时数据源的刷新策略。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)明确 `Never` 为默认值、`Always` 为始终刷新；栈外变更后的重查判断见下文“刷新条件与栈外变更排查”。

## 刷新条件与栈外变更排查

转发规则可能在栈外被改动（如控制台或其他流程调整了 `ForwardIp` 转发目标）。随后更新本资源栈时，查询结果刷新与否由 `RefreshOptions` 决定，与规则本身是否已变化无关：

- 省略 `RefreshOptions` 或显式设为 `Never`：更新资源栈时不会重新查询。省略该属性即默认 `Never`，数据源输出与 `Fn::GetAtt` 结果仍是上次查询的旧值。旧输出不代表规则现状，不能据此让下游继续按旧值配置，例如仍按旧的 `ForwardIp`、`EndpointId` 引用或生成配置。
- 要读取最新的 `ForwardIp`、`Vpcs` 等属性：显式设置 `RefreshOptions` 为 `Always` 后再更新资源栈，更新时重新查询规则现状。
- 刷新只重读属性，不创建、不修改规则；数据源始终保持只读。需要修改规则本身时另行走规则维护路径，见[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- 排查“栈更新后下游引用到的查询结果仍是旧值”：先看数据源是否省略了 `RefreshOptions`（即默认 `Never`），再确认规则改动是否发生在栈外。

## 输出与引用

`Fn::GetAtt` 输出属性与 `ALIYUN::PVTZ::Rule` 相同，完整列表见主入口“关键约束”。常用 `EndpointId` 取规则关联的端点 ID（`RuleLookup` 为示例逻辑 ID，实际以模板声明为准）：

```json
{"Fn::GetAtt": ["RuleLookup", "EndpointId"]}
```

## 易错边界

- `RuleId` 是必填输入，不是可取输出，不能用 `Fn::GetAtt` 反过来获取。
- 数据源查询失败或查错对象时，先确认规则确已存在且 ID 正确，再逐项核对 `RuleId` 绑定是否指向真正携带转发规则 ID 的参数或引用；误把其他业务参数或别的对象的 ID 绑给 `RuleId`，不会得到期望的查询结果，最后再排查模板引用。
- 栈更新后下游引用到过期属性时，按“刷新条件与栈外变更排查”判定：省略 `RefreshOptions` 即默认 `Never`，不会重新查询。
- `Vpcs`、`ForwardIp` 的嵌套结构以官方 schema 为准，不凭字段名推断层级。

## 官方来源

- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：`RuleId`、`RefreshOptions`（默认 `Never`）、返回值。
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)：规则与生效范围操作。
