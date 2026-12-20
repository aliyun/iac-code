# 复用与查询已有 SAE 命名空间

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接“不接管配置且已定位单目标”。多目标见[批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)，由列表收敛单目标时先读[匹配与基数排查](knowledge://clouds/aliyun/products/sae/sae-namespace-list-to-single-target.md)，接管配置见[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。本页是入口四步第 1 步的单目标分支，第 2–4 步按序见「决策顺序与可停点」。

## 决策顺序与可停点

入口四步在本页的落点：①选查询方式——已定位单目标且下游要单个标识或详情，用本类型并跳过列表盘点；②定刷新——跨栈更新仍要最新详情才显式传 `RefreshOptions: Always`，默认 `Never` 更新不重查（见「查询属性」）；③匹配与归属——命中后按完整 `NamespaceId` 确认目标，调用方已限定地域/租户时按权威期望逐项比对，地域用 `BelongRegion`（见「输出与易错边界」）；④放行或停止——已限定维度一致才交付，缺失、为空或无法取得即停止绑定并标记无法判定（见「输出与易错边界」）。只读接线、不用输出做迁入/替换判断时，读完「声明与接线」「查询属性」即可停，不预读[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。

## 何时采用

- 栈外已有命名空间（含地域默认命名空间），模板只读其标识、网络或运行详情：用 `DATASOURCE::SAE::Namespace`。它只查询，不创建、不导入、不纳管、不提供删除保护。
- 同栈先创建再读详情：`ALIYUN::SAE::Namespace` 仅输出 `NamespaceId`，网络、应用数、发布单状态靠数据源补齐；新建约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。

## 声明与接线

依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)，数据源声明在顶级 `Resources` 下，`Type` 为 `DATASOURCE::SAE::Namespace`，`Properties` 传查询条件；没有 `Datasources` 顶级节。局部写法：

```json
"NamespaceQuery": {
  "Type": "DATASOURCE::SAE::Namespace",
  "Properties": {"NamespaceId": {"Ref": "<参数名>"}}
}
```

- 外部输入建参数并用 `Ref` 绑定；调用方已指定参数名、固定值或引用表达式时按原样使用。同一输入只保留一个来源，不为已指定输入另建重复参数。
- 参数类型跟随资源定义：字符串用 `String`，对象或列表用 `Json`，整数用 `Number`；调用方要求的必填输入不设 `Default`。
- 参数名与属性名是两个命名域：属性名和输出属性名固定，参数名按调用方约定；不要因属性名出现在需求中就把它当作参数名。
- 读取返回值用 `{"Fn::GetAtt": ["<数据源逻辑ID>", "<输出属性名>"]}`，不用输入参数或资源本身替代资源返回值。
- 同栈先建后查时，`Properties.NamespaceId` 可引用创建资源输出 `NamespaceId` 并形成隐式依赖；无直接引用时用 `DependsOn`。条件化查询时，资源与输出绑定同一 `Condition`。

## 查询属性

三个属性均可选，无必须补齐的必填项；定位单目标仍应传入推荐标识（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)）：

- `NameSpaceShortId`：短版 ID，官方推荐；不带地域前缀，不超过 20 字符，仅小写英文字母和数字；拼写为 `NameSpace`。
- `NamespaceId`：完整 ID，既是查询属性也是输出名；是否可与短 ID 同时传入及优先级官方摘录未覆盖，需要时查官方定义，不臆造。
- `RefreshOptions`：`Always` 或 `Never`，默认 `Never`（更新栈不刷新）；需更新时重查显式传 `Always`。该枚举约束资源属性，不是参数校验要求。

短 ID 的长度与字符约束不得加到完整 `NamespaceId` 输入。

## 输出与易错边界

官方输出覆盖标识、网络、应用与发布单详情；迁移与接线常用 `NamespaceId`、`NameSpaceShortId`、`BelongRegion`、`VpcId`、`VSwitchId`、`SecurityGroupId`、`AppCount`、`LastChangeOrderId`、`LastChangeOrderRunning`、`LastChangeOrderStatus`，完整字段与含义见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)。调用方按业务语义在官方输出内定位属性名；例如“VPC 的 ID”用 `VpcId`。

- 查询成功不等于纳管、导入、删除保护或发布成功；发布单状态判读见[故障排查](knowledge://clouds/aliyun/products/sae/sae-namespace-troubleshooting.md)。
- 调用方已限定地域或租户时，查询成功不等于可放行：按权威期望逐项比对官方返回字段后再交付单目标，地域用 `BelongRegion`；租户字段是否返回未确认，先按[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)核实，不套用列表详情的 `RegionId`、`TenantId`。已限定维度缺失、为空或无法取得时停止绑定并标记无法判定；列表收敛来的单目标仍按[候选归属复核](knowledge://clouds/aliyun/products/sae/sae-namespace-candidate-ownership-check.md)执行。
- 默认 `RefreshOptions: Never` 下，栈更新后的旧输出不能当作当前应用数或发布单状态；动作前复核见[运行态复核](knowledge://clouds/aliyun/products/sae/sae-namespace-query-refresh-and-runtime-check.md)。
- 不要把列表数据源或创建资源的输出混用到本类型；也不要对创建资源引用 `VpcId`、`AppCount`。
- 查询未命中时核对标识拼写与地域；字段未覆盖或冲突按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)处理。
