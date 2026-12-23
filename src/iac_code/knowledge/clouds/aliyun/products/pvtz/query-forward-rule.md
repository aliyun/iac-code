# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

`DATASOURCE::PVTZ::Rule` 只读取单个既有转发规则详情：规则已存在（栈外、其他栈创建，或本栈先行创建），模板只需读取其属性，典型如取 `EndpointId` 供输出或其他资源引用。数据源不创建、不修改规则，也不接管既有规则生命周期；规则尚不存在时查询会失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。单分支条件复用时，数据源与引用其结果的输出共用同一条件（见主入口“核心选型”）；同一模板按条件在新建与复用间二选一时的互斥条件与 `Fn::If` 合并引用见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)。

## 依赖与输入

- 可写输入清单与必填/可选见主入口“核心选型”。创建资源的五个必填属性与输出属性 `Vpcs` 都不能写进数据源，也不要按输出属性（如 `EndpointId`）反推数据源输入。
- `RuleId`（String）必填且是唯一查询条件，目标规则须已存在，schema 未提供其他过滤属性；以参数传入时，存在性由调用方保证。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)中 `RuleId` 的约束列为“无”：没有默认值，也没有取值枚举，是无嵌套的纯 String 输入；产品侧只要求它是已存在转发规则的 ID，不要臆造取值限制，也不要改用端点 ID、域名等其他对象标识。
- `RefreshOptions`（String，可选）：只控制资源栈更新时是否重新查询，取值与判定见下文“刷新语义”；需求未要求控制栈更新重查时不必写入。
- 外部输入参数的必填性表达见主入口“关键约束”：不写 `Default` 即必填；`Required` 不参与参数校验，需求说“必填参数”时不要额外写入。
- 规则由本栈新建、需要把新规则 ID 交给数据源时，先按[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“变更与删除”确认 ID 获取方式再写引用；查询栈外既有规则、ID 经参数传入时不必读创建专题。

## 刷新语义与跨层排查

**刷新语义**（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）：`RefreshOptions` 取值 `Always`、`Never`，默认 `Never`。省略或设为 `Never`，更新资源栈时不会重新查询，数据源输出与 `Fn::GetAtt` 仍是上次查询的旧值；设为 `Always` 才在每次栈更新时重查规则现状，与规则本身有无变化无关。刷新只重读属性，不能修改规则，也不能让未绑定 VPC 的规则生效；旧输出不代表规则现状。

**跨层分流**：查询失败时先确认规则确已存在且 `RuleId` 正确。查询已成功、但下游拿到的转发信息仍异常时，按下列顺序定位，命中即停；上一层未排除前不改下一层配置，否则会把查错对象或过期结果误当规则故障。

1. **查错对象**——先查条件：返回的 `ZoneName`、`RuleName`、`EndpointId` 是否就是目标规则；误绑到另一条存在的规则时查询照样成功。不符即查错对象：按主入口“关键约束”核对 `RuleId` 绑定与下游 `Fn::GetAtt` 目标。停止条件：修正绑定后重新查询即可；此时不应先改 `RefreshOptions`，更不应改规则配置。
2. **过期结果**——先查条件：对象正确但下游仍用旧值，规则改动发生在栈外（控制台或其他流程调整了 `ForwardIp` 等），且本次栈更新未重查（见“刷新语义”）。停止条件：按“刷新语义”设为 `Always` 并更新资源栈；重查后下游恢复即停，仍异常才进入第 3 步。不应为迎合旧输出而改规则的转发目标或域名。
3. **规则层未生效或转发配置错误**——先查条件：前两步都已排除，确认读到的就是目标规则现状。此时才读[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“转发异常的排查顺序”，进入生效范围与转发配置排查；字段可更新性与替换/解绑顺序见该专题“变更与删除”。停止条件：在创建专题定位到具体原因后再修复生效范围或转发目标。

## 输出与引用

`Fn::GetAtt` 输出属性与 `ALIYUN::PVTZ::Rule` 相同，完整列表见主入口“关键约束”。常用 `EndpointId` 取规则关联的端点 ID（`RuleLookup` 为示例逻辑 ID，实际以模板声明为准）：

```json
{"Fn::GetAtt": ["RuleLookup", "EndpointId"]}
```

引用 `Vpcs`、`ForwardIp` 子字段前查官方 schema，不凭字段名推断层级。

## 官方来源

- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)：`RuleId`、`RefreshOptions`、返回值。
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)：规则与生效范围操作。
