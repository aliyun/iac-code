# 实例列表基数与目标身份核对（DATASOURCE::SearchEngine::Instances）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接入口「跨栈复用或盘点已有实例」分支：查询返回之后、写入下游引用之前，先确认结果基数与目标身份，唯一定位目标才进入[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。查询声明、参数绑定与输出表达式见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。字段语义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)为准：可选输入为 `InstanceId`、`ResourceGroupId`、`RefreshOptions`；返回 `InstanceIds`（实例 ID 列表）与 `Instances`（实例详情列表，详情含 `InstanceId`、`Description`、`UserName`、`ResourceGroupId`、`Spec`、`Status` 等）。

## 何时采用

跨栈接入或复用某一个已有实例，查询返回后、把某个列表项当作既定目标写入下游引用前。仅声明数据源或编写查询模板时，先按[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)完成绑定与输出表达式；静态模板不替代本页核对，实际接入前仍须执行。身份核对先于适用性核对：基数与身份不通过时不进入复用判断，也不改走「先挑一个再用」。纯盘点、只输出实例列表而不接入单个目标时不受唯一性限制，但输出须如实反映返回列表，不截断为首项。

## 先回读输入与输出证据

- 输入侧：资源 `Properties` 实际写了哪些过滤键（`InstanceId`/`ResourceGroupId`）、各键 `Ref` 指向的参数及传入值是否就是调用方目标实例 ID、`RefreshOptions` 是否符合要求、资源与输出所挂 `Condition` 当前是否成立。绑定与参数类型规则见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
- 输出侧：`Fn::GetAtt` 的逻辑 ID 与属性名是否正确，`InstanceIds` 与 `Instances` 各自的元素个数，以及每个详情项 `InstanceId` 的原值。回读两个列表的条数与成员；若不一致，按异常停止接入并核实，不任选一个列表采信。
- 匹配方式：用调用方目标实例 ID 与详情项 `InstanceId` 做完整字符串全等比较（区分大小写与首尾空格），不做前缀、包含或模糊匹配；统计命中项数，再与 `InstanceIds` 交叉核对是否指向同一实例。官方未说明两个列表的顺序对应关系，不要按下标假设一一对应。
- 没有目标 ID 时：调用方只给资源组或只说「复用已有实例」，就没有可匹配的身份依据；先取得调用方明确的目标实例 ID，不在返回列表里自行挑选。

## 空、单、多分支的放行与停止条件

| 实际返回 | 放行条件 | 停止条件与动作 |
| --- | --- | --- |
| 空列表 | 无放行路径 | 停止接入。先分清是资源未启用（`Condition` 不成立）、输出表达式取错，还是查询确实无结果；再回读过滤键与传入值是否写错、绑定是否误用另一资源的输入，并经控制台或产品 API 确认实例存在性与资源组归属。核实并修正输入后重查，仍为空则在产品侧确认，不放宽过滤凑结果。官方未说明空结果语义，不要把空列表当成「实例不存在」的确定结论。 |
| 单项 | 该详情项 `InstanceId` 与调用方目标 ID 全等，且仅此一项命中，两个返回列表核对一致 | 单项不等于目标：ID 不一致即停止接入并核实输入（常见于只按资源组查询）。调用方未给目标 ID 时也停止接入并先确认目标 ID，不要因「只有一条」就放行。 |
| 多项 | 按目标 ID 全等匹配后恰好命中一项，且 `InstanceIds` 也含该 ID | 命中零项，或多于一个详情项命中（含同一 ID 重复出现），都视为未唯一定位：停止接入，核实查询输入与范围。不默认取首项/末项，不按 `Description`、`UserName`、`Spec`、`CreateTime` 猜测目标。 |

- 放行后只把已确认的那一个实例 ID 传给下游，并进入[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)；停止时不放行接入，不写指向未确认列表项的下游引用，也不把查询结果当既定目标。
- `Description`、`UserName` 是可读标签，官方未赋予唯一性语义，不能作身份证据；`ResourceGroupId` 只说明归属，按资源组过滤返回的是列表，归属一致不等于目标身份。
- 刷新不是消歧手段：`RefreshOptions` 只决定栈更新时是否重新查询（`Never` 默认不刷新、`Always` 每次更新刷新），不改变基数与身份判定；反复刷新或改刷新策略既不能把多项变唯一，也不能替代输入核实。
- 数据源只读，不能借创建、变配或「修复」实例来凑出唯一目标；调用方明确要求「查不到就新建」时，那是调用方的显式决策，须其确认后走[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，不得自行把空结果或身份不明当作允许新建。
- 本核对是交付前的人工或外部流程，不在模板中对 `Instances` 输出加 `Condition`/`Fn::If` 自动分支代替；模板条件以调用方输入参数为准。唯一定位不等于适合复用，放行后仍须核对适用性。

## 重查的前置条件与停止边界

- 重查以输入侧确有修正为前提：纠正过滤键取值、改回误绑的参数、修正 `Fn::GetAtt` 的逻辑 ID/属性名或条件归属后，重新查询并重新执行上文空/单/多三分支。输入未变时重复查询或反复更新栈不产生新证据，也不改变基数与身份结论。
- 同一栈内修正输入后不要假定输出已反映新查询：官方只说明 `RefreshOptions` 决定栈更新时是否刷新数据源，未说明修改过滤输入在默认策略下是否触发重新查询。把上一轮返回当作重查证据会误判基数；须以本次实际返回，或控制台/产品 API 的查询结果为证据，刷新策略按调用方要求确定，不为消歧自行改动。
- 修正后重查仍为空、命中零项或命中多项：停止接入，把输入证据（写了哪些过滤键、各键 `Ref` 目标与传入值、条件是否成立）与返回证据（两个列表的条数、各详情项 `InstanceId`）一并交回调用方或产品侧确认；不放宽过滤凑结果，不改用 `Description`/`UserName` 挑选，不靠循环刷新改变结论。

## 官方未说明、不得臆断的部分

- `InstanceId` 与 `ResourceGroupId` 同时设置时的过滤组合语义（交集、并集或优先级）以及是否允许组合，官方资源文档未说明；`InstanceId` 过滤是否精确匹配也未说明。
- 返回列表的排序规则、是否分页或截断、`InstanceIds` 与 `Instances` 的顺序对应关系，官方未说明。
- 过滤值不存在或无匹配时返回空列表还是报错，官方未给出空结果语义。
- 以上按[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)用官方资源文档或 ROS `GetResourceType` 指定本类型复核；仍缺项就标记「未核实」，以实际返回为准做身份核对，不写成约束或校验白名单。正因过滤与排序语义未核实，「已按 ID 过滤」不能当作身份保证，必须对返回列表再做本页的 ID 匹配。这些是官方文档未描述的语义缺口，不是查证通道故障。

## 常见故障与配置排查顺序

1. 输出为空或取不到：若模板声明了 `Condition`，先确认数据源与输出所挂条件是否成立（未启用时没有查询结果，不等于实例不存在）；未声明条件时跳过该步，不为此新增条件。再核对 `Fn::GetAtt` 的逻辑 ID 与属性名，最后才回读过滤输入与传入值。
2. 属性或类型报错：先分清创建资源与只读查询各自支持的返回属性，对照见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)「创建与只读查询的返回属性对照」，不要把输入名当输出名。
3. 输入参数报错：按[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)逐项回读调用方明确绑定、其余参数命名与下游引用，确认没有误用另一资源的输入或开关类参数。
4. 结果与预期不符：按上文空/单/多分支处理；确认实例已变更而输出未变时才考虑刷新策略，见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)「刷新与输出排查」。
5. 身份唯一但适用性不通过：改走新建实例，不修改已有实例迁就调用方，见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。

## 易错边界

- 用 `InstanceIds` 的长度代替身份核对：长度只说明基数，不代表目标已确认。
- 目标实例 ID 变更或迁移到新实例后，用新 ID 重新查询并重新核对本页三分支，不沿用旧结论。
