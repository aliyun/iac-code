# PolarDB-X DrdsDB 常见故障与配置排查

本页处理 `ALIYUN::DRDS::DrdsDB`（建库）与 `DATASOURCE::DRDS::DrdsDB`（只读查询）的常见故障与配置排查：下游误绑定查询输出导致连接或标识排查走偏、输入参数错误、类型或输出错误、既有库配置变更与刷新旧值。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。返回字段释义依据 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)的返回值一节；建库资源“允许更新”与“无返回属性”依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。

## 何时采用

- 只读查询的输出被下游当作库名、实例标识或连接信息使用，或被回填成其他资源的输入，连接失败或标识对不上，排查方向走偏。
- 下游要连接地址、端口或实例 ID，而本地已核实返回清单未列出这些信息。
- 模板出现输入参数、类型或输出错误，需要逐个资源定位绑定与返回属性。
- 想靠改模板属性调整既有库配置，或栈更新后下游仍是旧库属性。
- 不适用：新库拆分选型见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；账号变更逐项判定见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)，账号栈操作失败分流见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)；迁移前基线记录与 `StorageType`/`SplitMode` 语义冲突处理见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。

## 输出误绑定判定：先对照官方释义，再谈连接

官方查询输入只有 `DrdsDatabaseName`（库名）与 `RefreshOptions`（刷新策略），没有实例 ID 输入。返回字段用途以官方返回值一节的逐属性释义为准，不按字段名猜：

- `DrdsDatabaseName`＝数据库名称，才是库名，也是已核实清单中唯一的库名来源；下游要库名就读它，不用 `Schema` 顶替。
- `Schema`＝系统为拆分后的数据库分配的 Schema ID，不是库名，不是访问地址或域名，也不是 `DrdsInstanceId` 或底层 RDS 实例 ID；本页也不认定它与连接串中的某个片段等价。
- `InstRole`＝实例角色，不是实例 ID，不表达实例规格、产品版本或读写地址；摘录未给出取值含义，不能据此推断主备或读写角色。
- `CreateTime`＝数据库创建时间，只用于对象核对（识别同名重建或换库），不作标识或地址。
- 完整 6 个已核实返回属性与一句话释义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；`StorageType`＝拆分模式、`SplitMode`＝数据库类型的反直觉释义与基线冲突处理见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)，二者都不是连接信息。

绑定前逐项对照（片段中 `<查询资源>` 为查询资源的逻辑 ID）：

```text
正确 库名：{"Fn::GetAtt": ["<查询资源>", "DrdsDatabaseName"]}
错误 库名/地址/实例 ID：末位改成 "Schema"（Schema ID）或 "InstRole"（实例角色）
```

判定与排查顺序：

1. **先修正输出绑定**：绑定输出前先写清下游要哪类信息（库名、拆分/类型基线、实例角色、Schema ID、创建时间，还是连接信息或实例 ID），再把下游每个引用逐项对照官方释义，不等连接或标识报错才回头核对。未经核实不得把 `Schema` 当库名或访问地址、`InstRole` 当实例 ID；`Schema`、`InstRole`、`DrdsDatabaseName` 与 `DrdsInstanceId`、底层 RDS 实例 ID 指向不同对象，不能互相替代。发现误绑先改绑正确返回属性，再重跑连接或标识排查，避免在错误取值上继续定位；清单里没有对应属性就进入第 2 步，不用近似字段替代，也不改属性名、造别名让错误绑定看似成立，更不先删输出或换资源来绕过判定。
2. **访问地址另查已核实来源**：官方摘录的返回清单未列访问地址、端口与实例 ID，不能从该数据源输出连接地址，也不能把 `Schema` 当连接串。**未列 ≠ 不存在**：这只说明本地没有已核实来源，不能推断产品不提供连接信息，更不能臆造地址或端口。确需数据库访问地址时，本栈若管理实例级账号，`ALIYUN::DRDS::Account` 的返回属性 `Host` 官方释义为数据库访问地址（该资源返回清单同样未列 `InstanceId`，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)，释义出处见 [`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)）；否则向库/实例的管理方（控制台或管理该库的栈）与官方连接资料确认，实例级连接地址按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)查证。查询成功只说明库存在且属性可读，不证明连接可用、账号权限或运行时健康，不承诺云端结果。
3. **再核对下游是否确需这些输出**：绑定修正后，只保留调用方要求或下游确实引用的 `Fn::GetAtt` 输出；无取值需求时不追加查询或输出，为“验证能力”或凑齐字段而追加的数据源与输出去掉，产品能力验证也不是追加查询的理由。
4. **复核绑定与时效**：确认输出仍经 `Fn::GetAtt` 读数据源返回属性、不是回显输入参数，并与库侧实际值逐项比对；默认 `RefreshOptions=Never` 时输出可能是上一次查询快照，按[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)判定时效。
5. **语义冲突不臆测**：官方摘录未给出返回属性的类型、取值集合与完整语义，需要时查[官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，不据属性名推断，也不改绑其他属性来“绕过”冲突；冲突未消解不推进变更。

## 输入参数问题排查

- 先核对资源选型与绑定：只读查询用 `DATASOURCE::DRDS::DrdsDB`，建库用 `ALIYUN::DRDS::DrdsDB`，实例级账号用 `ALIYUN::DRDS::Account`；业务/交付/生命周期开关只作 `Condition` 或输出条件，不作库名、实例 ID 或刷新策略取值。
- 逐个资源核对输入与下游引用：数据源输入只有 `DrdsDatabaseName`、`RefreshOptions`；创建侧库名是 `DbName`、实例是 `DrdsInstanceId`；账号侧实例是 `InstanceId`、账号名是 `DrdsAccountName`。这些字段分属不同资源，不能互相替代，也不要把另一资源的输入误绑到当前资源；逐个检查每个 `Ref` 是否指向与之一一对应的输入参数，下游 `Ref`/`Fn::GetAtt` 是否仍指向原资源逻辑 ID。字段类型与必填范围见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，本页不重复。
- 检查返回属性被回填成输入：`Schema`（Schema ID）与 `InstRole`（实例角色）不是库名或实例 ID，不能回填成下一次查询的 `DrdsDatabaseName` 或建库资源的 `DrdsInstanceId`，否则后续查询与建库指向错误对象；可回填作库名的只有返回属性 `DrdsDatabaseName`，且须与目标库一致。`StorageType`/`SplitMode` 释义反直觉，回填前按[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)消解冲突，不当拆分方式或存储类型输入。
- `DrdsDatabaseName`、`RefreshOptions` 为 String；`RefreshOptions` 的 `Never`/`Always` 是资源属性枚举，由 ROS 在属性处校验。字段类型与完整约束见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 类型或输出错误排查

- 创建与只读查询各自支持的返回属性不同：`ALIYUN::DRDS::DrdsDB` 官方返回值为无，没有 `Fn::GetAtt` 返回属性；库属性只来自 `DATASOURCE::DRDS::DrdsDB` 的已核实返回属性，经 `Fn::GetAtt` 读取，不回显输入参数。
- 同为创建资源的 `ALIYUN::DRDS::Account` 官方提供 `Fn::GetAtt` 返回（账号名、`Host` 访问地址、账号类型等），不要把建库资源“无返回属性”的结论套到账号资源，也不要把数据源返回清单套到建库资源。`ALIYUN::PolarDBX::Database` 同样提供 `Fn::GetAtt`（含 `DatabaseName`），DRDS 建库资源“无返回属性”的结论不适用于它，见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- 输入 `DrdsDatabaseName` 与同名返回属性一个是查询条件、一个是查询结果；输出库名读返回属性，不用输入参数替代。
- **输出表达式写法**：`Fn::GetAtt` 取两元素数组 `[资源逻辑 ID, 返回属性名]`，属性名只取官方返回清单（见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)）。调用方以业务措辞描述返回属性时按官方释义映射（“数据库名称”对应 `DrdsDatabaseName`），不另猜别名（建库侧输入 `DbName` 不在数据源返回清单内）。

## 配置变更与刷新旧值排查

- **变更类诉求**：改既有库拆分、挂载实例、存储类型、库名、编码、账号或密码时，先按[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)逐项核对“允许更新”；建库资源全部 10 个属性均为“否”，命中后先定替代路径，不把改模板属性当生效路径，也不臆测报错或替换行为。
- **栈更新后输出仍是旧值**：先核对 `RefreshOptions` 是否仍为默认 `Never`；需要最新值时显式改 `Always` 再更新栈，并按[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)复核，不臆测报错行为。
- **查询早于创建**：先确认创建资源成功，并核对 `DependsOn` 或等效依赖与两侧库名一致；库名相同本身不保证执行顺序。
- **可选字段滥用**：`RefreshOptions`、拆分字段、编码、账号和密码只在业务需要或官方条件必填时写入，不为“更完整”补齐可选默认值。

## 容易踩什么坑

- 按字段名猜用途：把 `Schema` 当库名或访问地址、把 `InstRole` 当实例 ID，连接与标识排查从一开始就走偏。
- 把“摘录未列”读成“产品没有”，或反过来臆造连接地址、端口与实例 ID。
- 把查询成功当连接可用或云端结果承诺：只读查询不验证连接、权限与运行时健康。
- 把另一资源的输入或返回清单互套：建库、数据源、账号三者字段与返回各自独立。
- 把刷新当改配置：`RefreshOptions` 只控制查询刷新，不写库。
- 把误绑定当刷新问题：值含义从来就不对时，改 `RefreshOptions` 或反复更新栈都不会变成正确用途；先修正绑定，值正确但旧再查刷新策略。
- 先删输出绕过问题：用途判定没纠正就删输出或改资源，下游拿到的仍是错对象；纠正后再判断是否需要该输出。
- 未核实即改绑其他属性来“绕过”语义冲突：先对照官方释义，冲突未消解不推进变更。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
