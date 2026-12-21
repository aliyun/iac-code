# PolarDB-X 只读查询刷新策略与输出复核

本页面向既有数据库由控制台或其他栈管理、本栈用 `DATASOURCE::DRDS::DrdsDB` 按库名只读查询并把库属性传给下游的用户：判定栈更新后是否需要重新查询、`RefreshOptions` 该用默认还是显式刷新，以及更新前后如何复核输出。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；输入与返回属性清单见 [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。生效条件依据 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)正文的属性表。

PolarDB-X 2.0 数据库清单数据源 [`DATASOURCE::PolarDBX::Databases`](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases) 的 `RefreshOptions` 官方定义同样为 `Never`（默认）/`Always` 两种栈更新刷新语义；其实例 ID、库名输入与名称/详情输出选择见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)。

实例清单数据源 [`DATASOURCE::DRDS::DrdsInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances) 的 `RefreshOptions` 官方定义同样为 `Never`（默认）/`Always` 两种栈更新刷新语义；其实例类型、描述、资源组筛选与 `InstanceIds`/`Instances` 输出选择见[DRDS 实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)。

刷新取值未定、默认与显式取舍或更新后输出仍是旧值时读本页；只做绑定与输出判断时，`RefreshOptions` 的枚举、类型与参数规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 何时采用

- 数据库已存在且不由本栈创建或管理（控制台或其他栈负责），本栈只按库名查询属性，输出或下游资源引用这些属性。
- 本栈之后还会更新（改参数、改其他资源），需要判断更新后下游拿到的是上一次查询的旧值，还是重新查询的新值。
- 栈更新后发现下游仍是旧库属性，需要区分是策略预期还是绑定错误。
- 下游把输出当库名、实例标识或连接信息、症状指向连不上或标识对不上时，先按[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)核对字段用途与来源，再回本页判定时效。
- 迁移既有库配置前要记录只读基线：本页的复核步骤用于确认基线时效，返回属性的官方释义与核对项见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- 不适用于本栈建库：`ALIYUN::DRDS::DrdsDB` 没有 `Fn::GetAtt` 返回属性，先创建再按同一库名查询并建立依赖，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。也不适用于改库配置：刷新只重新查询、不写库，建库资源属性全部不允许原地更新，见[数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。

## 依赖与前提

- 库已存在且库名已知：`DrdsDatabaseName` 是查询条件；数据源不创建、不修改、不删除数据库，也不管理实例生命周期。
- 下游取值依赖返回属性：库属性经 `Fn::GetAtt` 读取，已核实清单与官方语义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。输入 `DrdsDatabaseName` 与返回属性 `DrdsDatabaseName` 同名不同义，输出库名读返回属性，不用输入参数替代。
- 刷新由本资源栈的更新操作触发，不是库侧变更本身；官方摘录只定义栈更新时的刷新行为，未给出定时刷新、实时同步或栈外事件触发机制。两次更新之间库侧变化不会自动反映到输出，要取新值需再次更新栈并按策略复核。

## 官方判定：允许更新 ≠ 更新会重新查询

官方属性表把 `DrdsDatabaseName`（String，必填）与 `RefreshOptions`（String，可选）的“允许更新”都标为“是”，并给出 `RefreshOptions` 两种取值在栈更新时的语义：

| 取值 | 官方语义 | 对下游取值的含义 |
| --- | --- | --- |
| `Never`（默认值） | 更新堆栈时，从不刷新数据源资源 | 栈更新不重新查询，`Fn::GetAtt` 沿用上一次查询结果 |
| `Always` | 更新堆栈时，始终刷新数据源资源 | 每次栈更新都重新查询，输出反映本次查询结果 |

- “允许更新”只说明该输入可以在栈更新中改值（把 `Never` 改成 `Always` 本身是允许的更新），推不出“更新会自动重查”。
- 是否重新查询由 `RefreshOptions` 的取值决定：省略该属性即默认 `Never`，即使栈更新成功、其他参数变了，数据源也不重新查询，`Fn::GetAtt` 读到的仍是既有查询的旧值。需要最新库属性时必须显式取 `Always`；“显式”指取值不是默认 `Never`，不指必须写成字面量，参数化后由调用方传入 `Always` 同样满足。
- `Always` 只作用于该数据源资源的查询刷新，不是下游变更或云端结果开关：不承诺刷新必然触发下游资源变更——下游是否随输出取值变化而更新，按其各自“允许更新”语义单独判定（如 `ALIYUN::DRDS::DrdsDB` 全部 10 个属性均为“否”，见[数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)）；也不承诺特定云端结果，云端查询是否成功、返回什么值，以栈事件与下方输出复核步骤为准。
- 官方正文只定义上述两种取值在栈更新时的数据源刷新行为。首次创建、资源替换等场景的查询细节，由 `Never` 改为 `Always` 的那一次更新是否已重查，以及只改查询条件 `DrdsDatabaseName` 的那一次更新在 `Never` 下是否已按新库名重查，摘录均未说明；不推断，按下方步骤复核输出和下游取值，必要时查官方资源定义或目标环境 `GetResourceType`。

## 策略选择条件

判定只回答一个问题：这次栈更新后，下游要不要拿到库的当前属性？栈更新成功本身不证明查询已重查；默认 `Never` 下读到的仍是上一次查询结果，别据此推进迁移或下游绑定。

| 业务情形 | 选择 | 依据 |
| --- | --- | --- |
| 下游只用库名等稳定标识，或接受首次查询的属性快照 | `Never`（默认，可省略） | 栈更新不重查，输出保持稳定 |
| 库可能在控制台或其他栈被调整，下游或迁移基线需随栈更新持续核对最新属性 | 显式 `Always` | 默认 `Never` 不因栈更新重查，必须显式开启；旧拆分模式、实例角色等基线可能误导迁移或下游绑定 |
| 本次只改模板其他部分，不需要重查 | 保持 `Never` | 不引入不必要的重新查询 |
| 已用默认策略、后来需要最新值 | 把 `RefreshOptions` 改为 `Always` 再提交栈更新 | 该属性允许更新；该次是否已取新值以输出复核为准 |
| 取值由外部输入传入 | 保持参数化，按场景传 `Always`/`Never` | 本页只判定该传哪个值，参数化不改变刷新语义 |
| 想改库的拆分、存储、编码等配置 | 不靠刷新解决 | 刷新不写库；建库属性不允许原地更新，另选替代路径 |

## 更新前后输出复核步骤

1. **记录更新前基线**：记录本栈输出中来自该数据源的各 `Fn::GetAtt` 值，并从库的管理方（控制台或管理该库的栈）确认同一属性的实际值，作为对照。
2. **核对策略与绑定**：确认 `RefreshOptions` 是字面量还是 `Ref` 参数；参数化时核对本次更新实际传入的取值（原文大小写 `Always`/`Never`），未写该属性且未传值时按默认 `Never` 判定。同时确认输出仍 `Fn::GetAtt` 该数据源的返回属性，不是回显输入参数。
3. **提交栈更新**：在库侧发生已知变更后更新本栈；只改库侧而不更新本栈，不满足官方定义的刷新触发条件。
4. **更新后逐项比对**：回读栈输出与下游引用值，与库侧实际值逐项比对。`Never` 下输出保持旧值属于策略预期，不是故障；`Always` 下输出应反映本次查询结果。
5. **仍旧值时排查**：先确认本次确实执行了栈更新、数据源资源未被条件排除、取值拼写与绑定正确；需要最新值而策略仍是 `Never` 时改 `Always` 后再次更新并复核。仍不一致时看栈事件与资源状态确认查询是否成功，最后核对目标环境 schema，不臆测缓存时长、报错或替换行为。

## 可检查的判定例

通用场景，占位符示意，非完整模板：

- **例 A（默认不重查）**：库由其他栈管理，本栈省略 `RefreshOptions`，把数据源返回的某项库属性（如 `StorageType`，官方语义为数据库拆分模式）输出给下游。库侧该值变化后本栈因其他原因更新：输出仍是既有查询结果。下游这次更新后要最新值就必须显式 `Always`。
- **例 B（显式刷新）**：同场景取 `Always`，库侧变化后提交栈更新会重新查询；输出是否与库侧当前值一致仍按上节比对确认，不凭取值推断已生效。
- **例 C（允许更新≠重查）**：仅把 `RefreshOptions` 由 `Never` 改为 `Always` 并提交更新，改值可行；该次是否已取到新值以输出复核为准。
- **例 D（改查询对象）**：下游只引用 `DrdsDatabaseName` 这类稳定标识且接受首次快照时保持默认 `Never`，不显式补默认值。要查另一个库就改查询条件 `DrdsDatabaseName`（允许更新），而不是指望刷新策略改变查询对象；`Never` 下该次是否已按新库名重查同样以输出复核为准，确需新库当前属性时显式 `Always` 后再次更新并复核。

最短局部片段（只示意取值，不示意绑定方式，非完整模板）：

```json
"RefreshOptions": "Always"
```

该片段只固定取值。`RefreshOptions` 被点名为外部输入且未给取值时保持一一对应的参数绑定（`"RefreshOptions": {"Ref": "<参数名>"}`），`Always` 作为本次部署传入值，不改成字面量、也不删掉该参数；参数键与命名规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 容易踩什么坑

- **把“允许更新”当“会重查”**：两个输入允许更新均为“是”，但默认 `Never` 在栈更新时从不刷新，需要最新库属性必须显式 `Always`。
- **把策略结论当绑定写法**：为“确保刷新”把外部输入 `RefreshOptions` 写成字面量 `Always` 并删掉对应参数，会丢失按场景传值的路径；取值决策与取值来源分别判定。
- **把 `Always` 当实时同步、定时刷新或下游变更开关**：只在栈更新时重查，两次更新之间库侧变化不会自动反映；也不承诺下游资源必然变更或特定云端结果。
- **用 `RefreshOptions` 改库配置**：它只控制数据源查询刷新，不修改拆分方式、存储类型或账号密码，也不能绕过建库资源的不允许更新结论。
- **输出回显输入参数**：库名输入与返回属性同名不同义，输出读返回属性。
- **同栈创建后查询**：先保证创建与查询的依赖和两侧库名一致，再谈刷新策略。
- **为“更完整”补默认值**：不需要刷新时保持省略或 `Never`；`Never`/`Always` 是资源属性枚举，由 ROS 在属性处校验，字段边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
