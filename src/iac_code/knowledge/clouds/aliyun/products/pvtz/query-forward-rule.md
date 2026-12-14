# 查询与复用既有转发规则（DATASOURCE::PVTZ::Rule）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

规则已存在（栈外、其他栈或本栈先行创建），模板只需读取其属性（典型如取 `EndpointId` 供输出或引用）时用本数据源。只读，不创建不修改；规则不存在即查询失败，不能靠它补齐规则，创建改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；存量规则入栈的导入核实与保留保护见该专题“迁移与既有资源保护”。按环境/开关决定是否查询时，数据源与引用其结果的输出用同一条件（写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 依赖与输入

- `RuleId`（String）必填且是唯一查询条件，目标规则须已存在，schema 无其他过滤属性；以参数传入时存在性由调用方保证。
- `RefreshOptions`（String，可选）：栈更新时的刷新策略，`Always` 重新查询、`Never` 不重新查询保留原结果；默认值在可用来源中被截断未核实，以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)或 `GetResourceType` 为准，行为敏感时显式设置，未被要求时不补写默认值。
- 查询本栈新建规则时：创建资源输出不含 `RuleId`、其 `Ref` 返回值未核实，先按创建专题“返回值与引用”确认再写引用。

## 输出与引用

`Fn::GetAtt` 输出与 `ALIYUN::PVTZ::Rule` 完全相同（八项），清单、示例与子字段边界见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“返回值与引用”（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)）。`RuleId` 只是本数据源必填输入，不是输出，不能用 `Fn::GetAtt` 反取。

## 易错边界

- 查询失败先确认规则确已存在且 ID 正确，再排查模板引用。
- 栈更新后想拿最新状态需确认 `RefreshOptions` 刷新行为，沿用旧结果可能读到过期属性。
