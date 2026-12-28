# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

## 何时采用

用 `DATASOURCE::PVTZ::Rule` 读取单条既有规则。规则由原维护方管理。目标不存在时查询失败，需先[创建规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。单分支部署时数据源和输出共用条件，按环境切换见[条件部署](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 依赖与输入

- `RuleId`（String）是唯一查询条件。调用方须提供已存在的规则 ID。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)未指定默认值或枚举。
- `RefreshOptions`（String，可选）：只控制资源栈更新时是否重新查询，取值与判定见下文“刷新语义”；需求未要求控制栈更新重查时不必写入。
- 外部输入参数的必填性表达见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)：不写 `Default` 即必填；`Required` 不参与参数校验，需求说“必填参数”时不要额外写入。
- 规则由本栈新建、需要把新规则 ID 交给数据源时，先按[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“变更与删除”确认 ID 获取方式再写引用；查询栈外既有规则、ID 经参数传入时不必读创建专题。

## 刷新语义与跨层排查

**刷新语义**（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）：`RefreshOptions` 取值 `Always`、`Never`，默认 `Never`。省略或设为 `Never`，更新资源栈时不会重新查询，数据源输出与 `Fn::GetAtt` 仍是上次查询的旧值；设为 `Always` 才在每次栈更新时重查规则现状，与规则本身有无变化无关。刷新只重读属性，不能修改规则，也不能让未绑定 VPC 的规则生效；旧输出不代表规则现状。

查询失败时确认规则存在且 `RuleId` 正确。查询成功但下游结果异常时，依次排查，恢复后停止。

1. **对象**：核对 `ZoneName`、`RuleName`、`EndpointId`。指向其他规则时，修正 `RuleId` 与下游 `Fn::GetAtt` 绑定后重新查询。
2. **刷新**：若栈外已修改 `ForwardIp` 等属性，且栈更新未重查，设置 `RefreshOptions` 为 `Always` 并更新栈。
3. **生效范围与转发**：确认已读到目标规则的最新配置后，按[转发异常排查顺序](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)定位并修复。

## 输出与引用

`Fn::GetAtt` 输出属性与 `ALIYUN::PVTZ::Rule` 相同，完整列表见[输入与输出约束](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。常用 `EndpointId` 取规则关联的端点 ID（`RuleLookup` 为示例逻辑 ID，实际以模板声明为准）：

```json
{"Fn::GetAtt": ["RuleLookup", "EndpointId"]}
```

引用 `Vpcs`、`ForwardIp` 子字段前查官方 schema，不凭字段名推断层级。

## 官方来源

- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：`RuleId`、`RefreshOptions`、返回值。
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)：规则与生效范围操作。
