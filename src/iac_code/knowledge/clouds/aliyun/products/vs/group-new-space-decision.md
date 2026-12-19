# 新建视频监控空间的决策顺序与查阅路径

本页是新建 `ALIYUN::VS::Group` 空间（由当前 ROS 栈创建并管理生命周期）的一页式执行清单。**标准新建只读本页即可生成**（可与产品入口同轮读取）：字段约束、输入绑定与命名、参数与输出写入、引用写法、模板结构及与通用模板约定的取舍均已闭合。产品用途与选型见[VS 产品入口](knowledge://clouds/aliyun/products/vs/vs.md)；字段依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 何时采用与何时停止查阅

- 适用：生命周期已定为新建、接入协议明确、必填取值可由调用方提供，且无混合接入或目标 schema 版本差异。
- 停止条件：五步一次判定后直接进入生成。调用方给出专用参数绑定、命名约定与输出引用要求仍属标准新建（绑定见“输入绑定与命名”，输出见第 5 步），不是绑定冲突或约定缺失；不预读其他专题备用，不为确认命名、`Id` 拼写或 `Fn::GetAtt` 写法另开页面，也不为“再确认一次”重复联网复核同一官方页。只有查阅表例外列真实成立才展开对应专题。
- 不适用：仅引用既有空间、迁移或更新栈内空间走[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)；创建成功后的接入/播放异常走[故障排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)，不在新建顺序里排查运行时故障。

## 固定决策顺序

前一步未定不进入下一步；每步只用本页事实或查阅表指向的例外专题，不在多处重复翻查同一字段。

1. **先定生命周期归属**：确认空间由当前栈新建还是复用既有空间。新建才继续本顺序；复用由外部提供既有标识，不新建同语义副本，见[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“同栈创建还是复用”。
2. **再定接入协议 `InProtocol`**：必须先于任何下游输出引用确定。常见示例为 `gb28181`（国标设备接入）与 `rtmp`（推流接入），摘录不是完整枚举；不写成列表，也不预写 `gb28181,rtmp` 组合。协议决定两件事：`PushDomain` 仅在 `rtmp` 接入实际生效；`GbId`、`GbIp`、`GbPort` 仅 `gb28181` 接入适用，`Id` 的适用性与接入协议无关。混合接入源是否拆分空间见[能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“混合接入源的空间划分”，单一明确接入不触发该节。
3. **一次取齐六项必填输入**：一次性备齐，不逐项零散确认；域名、地域等环境事实由调用方提供，不硬编码未核实取值。
   - `Name`：空间名称，长度 4~64 位，可包含大写字母、小写字母、数字、短划线（-）。
   - `InProtocol`：接入协议，按第 2 步确定。
   - `OutProtocol`：播放协议，字符串；官方声明多值用英文逗号（,）分隔，常见示例 `flv`、`hls`、`rtmp` 不是完整校验白名单；不改列表类型，不用中文逗号或空格分隔。
   - `PlayDomain`：播流域名，由调用方提供，不能用推流域名替代。
   - `PushDomain`：推流域名，由调用方提供；schema 必填，`gb28181` 接入同样不省略，只是业务生效仅限 `rtmp`。
   - `Region`：空间所属地域即服务中心，由调用方提供；官方摘要未给出地域枚举。
   同栈声明多个空间时逐个独立备齐，取值不自动共享。
4. **再按业务逐项决定五个可选项**：无业务要求或明确取值时不为“看起来完整”补默认值；调用方明确要求保留的必须写入，即使等于服务默认值。
   - `App`：应用名，官方默认 `live`，支持数字、大写字母、小写字母、下划线（_）或短划线（-）；本资源唯一不可更新属性，创建前定妥，创建后变更走更新边界而非原地改写。
   - `Enabled`：是否启用空间，boolean，官方默认 `false`；需创建后立即使用空间时显式确认置 `true`。它不决定 ROS 资源是否被创建。
   - `LazyPull`：是否启用按需拉流，boolean，官方默认 `false`；属播放策略取舍，性能与计费结论官方摘要未给出。
   - `Callback`：设备状态或流状态更新时的回调地址，仅在业务需要状态事件触发外部处理时配置；本资源不创建回调服务，也不验证回调可达性。
   - `Description`：空间描述，仅在需要说明空间用途时写入。
5. **最后按接入协议选择输出**：空间标识统一用 `Fn::GetAtt` 读取本模板实际声明的该空间资源逻辑 ID 的 `Id`。官方拼写就是 `Id`，调用方用中文泛称「ID」或其他大小写指代同一返回值时仍按 `Id` 落地，不改写、不另造别名。`GbId`、`GbIp`、`GbPort` 仅 `gb28181` 空间适用，与空间 ID 语义不同、不能互相替代；接入协议由参数传入且未限定 `gb28181` 时输出只用 `Id`。不用输入参数、固定值、产品类型名、另一资源或只读查询类资源的输出顶替返回值，也不用对资源自身的 `Ref` 冒充返回值。条件创建且仅创建时输出时，资源与引用它的输出关联同一条件（[官方 Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs) 的 `Condition` 为 true 才输出）。

## 生成所需最小闭合事实

- **字段集合闭合为 11 项**：必填 6 项 `Name`、`InProtocol`、`OutProtocol`、`PlayDomain`、`PushDomain`、`Region`；可选 5 项 `App`、`Callback`、`Description`、`Enabled`、`LazyPull`。这是本资源的完整字段集合，属性名按官方原样拼写，全部位于资源 `Properties` 下，不另造别名。
- **类型映射**：`Enabled`、`LazyPull` 为 boolean，参数层用 `Boolean`；其余 9 项为 string，参数层用 `String`。本资源没有 Number/Json 属性，由属性映射的参数不会出现 `Number` 或 `Json`，也不触发 Json 参数的 `NoEcho` 脱敏要求。
- **输入绑定与命名**：全部必填属性＋调用方明确要求保留的可选属性逐项建立“属性→输入来源”。调用方给定固定值或显式参数绑定优先，已承接属性不再默认命名；以异名专用参数交付某属性时保留该参数名，不改名为属性名，也不另生成默认参数。其余输入按调用方给定命名约定各建一个参数：约定本身即最终规则，按约定直接落地，不在本目录、其他产品页或通用模板页检索命名示例、确认分隔符；无显式约定时不自行拼接，按查阅表例外处理。同一属性至多一个参数，参数名冲突保留显式绑定。资源逻辑 ID、属性名与参数名是三层标识，不自动同名，产品类型名不是逻辑 ID。条件/开关等另行要求的非属性参数单独声明，不写入 `Properties`，除非明确绑定到某属性。
- **参数与输出写入边界**：必填且无默认值靠不写 `Default` 实现；`Required` 只是前端标记、不参与参数校验，不能替代省略 `Default`，调用方文字中的“必填参数”是校验语义而非书写指令。`Default`、`AllowedValues`、`NoEcho`、`Required`、`AssociationProperty`、`AssociationPropertyMetadata`、`Description`、`Label` 等参数层键，以及输出层 `Description`、`Label`、`Condition`，只在调用方点名时按其给定字段与值写入对应参数或输出定义内，不由资源 schema 自动追加；官方摘录的协议取值是常见示例而非完整枚举，不据此自造取值限制。依据[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)。
- **模板结构与引用写法**：顶层保留必选 `ROSTemplateFormatVersion`（`2015-09-01`）与 `Parameters`/`Resources`/`Outputs`。属性输入写 `{"Ref": "<参数名>"}`，返回值写 `{"Fn::GetAtt": ["<本模板资源逻辑 ID>", "Id"]}`；写法到此闭合，不为确认语法另开专题、产品入口或通用模板页。见[官方模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。

## 与通用模板约定的优先级

官方 schema 里参数只有 `Type` 必需、输出只有 `Value` 必需，其余装饰键均可选（依据上文官方 Parameters 与 Outputs 页）。通用技能或通用模板页的“参数统一加 `AssociationProperty`”“输出统一加 `Label`/`Description`”“默认加 `Conditions`/`DependsOn`”是通用建议，不是 `ALIYUN::VS::Group` 的 schema 要求；与调用方“仅使用指定字段”冲突时一律以调用方约束为准：未被点名的装饰键与顶层可选段不写入。该取舍一次判定即生效；通用流程要求读取通用模板页时照常执行，但其建议不改变已判定取舍，同类建议再现不重复权衡、不逐句重述调用方要求、不另开专题或增加查阅。生成后一次回读完成 JSON 解析、六项必填齐备、点名可选项保留、参数类型映射与输出 `Id` 引用核对，通过即交付，不重复复核同一结论。

## 查阅路径与一次判定

常规新建按下表定位；字段拼写、类型与必填性按上方 11 项闭合清单一次判定。

| 判定 | 本页位置 | 仅何时展开例外入口 |
| --- | --- | --- |
| 生命周期归属 | 第 1 步 | 复用、迁移或更新：[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“同栈创建还是复用”“配置迁移与既有空间的更新边界” |
| 接入协议与条件生效 | 第 2 步 | 混合接入、协议多值或能力未核实：[能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“混合接入源的空间划分” |
| 必填清单与输入绑定 | 第 3 步 | 真实绑定冲突（同一属性多路输入、默认名覆盖显式参数且无法消解）、调用方未给命名约定、去重异常：[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“外部输入与输出引用的复核” |
| 可选项取舍 | 第 4 步 | 默认值已在第 4 步闭合；仅当调用方要求与官方默认值语义相抵触、`Callback` 能力边界未核实或涉及创建后变更：[能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“状态回调的采用条件与能力边界”；[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“字段写入取舍” |
| 输出适用性与属性拼写 | 第 5 步 | 输出属性名不在官方返回值清单或条件引用异常：[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“外部输入与输出引用的复核”；[能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)的“输出属性” |
| 模板结构、引用写法与通用建议 | “生成所需最小闭合事实”与“与通用模板约定的优先级” | 仅本页未覆盖的通用函数或跨产品资源才查[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；与调用方限定字段冲突时按本页一次判定 |

仅清单外字段、目标 schema 版本差异、完整枚举或冲突项才查 `ROS/GetResourceType`；一次只走一个入口，域名解析或连接失败即在线渠道整体不可用，保持未知并按已记录结论生成，不换工具反复探路。完整核对边界见[创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“资料核对边界”。

## 易错边界

- 顺序错位：先写下游 `Fn::GetAtt` 再定 `InProtocol`，会误用 `Gb*` 输出或漏判 `PushDomain` 生效范围；`gb28181` 漏填 `PushDomain` 是必填缺失，不是“仅 `rtmp` 生效”的例外。
- 参数层越界：用 `Required: true` 表达“必填”，或为“看起来完整”补写未被要求的可选字段与元数据。
- 语义混淆：`Enabled` 默认 `false` 不等于资源不创建；`App` 不可更新，创建后再改走更新边界而非原地改写。
