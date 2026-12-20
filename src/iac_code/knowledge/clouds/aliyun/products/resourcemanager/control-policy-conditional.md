# 按条件创建管控策略

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」；属性约束、参数类型与输出见[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)，角色与资源组查询的条件处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)。栈外既有策略纳入模板的归属与保护见[既有管控策略纳入模板的归属与保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-control-policy.md)。本页只补管控策略的条件创建排障。

## 何时采用

同一模板服务多环境，调用方用 `String` 环境参数（可用 `AllowedValues` 限定）决定仅在指定环境创建 `ALIYUN::ResourceManager::ControlPolicy`，条件不成立时不创建；调用方未要求条件时不声明 `Conditions`，按[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)补齐属性即可。

## 条件链与预期跳过判定

逐环节核对，任一不一致可致条件永不成立或启用环境颠倒；`Fn::Equals` 写法与最短示例见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「条件链与语义核对」。

1. 调用方实际环境取值 → `Fn::Equals` 的比较字面量（`Ref` 环境参数）→ 字面量须在参数 `AllowedValues` 中，拼写、大小写一致。
2. 策略资源所挂 `Condition` 名与 `Conditions` 声明逐字一致，不另造同语义条件；调用方要求保留的条件与参数不因排查删除。
3. 名称一致仍须核语义：字面量须对应要求创建该策略的环境；挂成另一个合法条件会颠倒启用环境，资源与输出各挂不同条件时先判定哪方挂错并修正。
4. 分流：核对一致且条件不成立是预期跳过，进入「下游引用处置」；任一环节不一致，或「配置核对」发现必填缺失、取值或类型不合规，属配置不合规，先修配置，不把配置错误当预期跳过，也不为消错删条件或强行创建。

## 配置核对

- 条件应成立但策略未按预期配置时，按[创建自定义管控策略](knowledge://clouds/aliyun/products/resourcemanager/create-control-policy.md)「依赖与配置判断」「调用方绑定与输出」逐项核对：必填属性是否齐备，参数类型、名称/内容/描述约束、`EffectScope` 取值与不可更新、逐项绑定和输出属性是否符合官方定义，参数级 `AllowedValues` 等约束字段是否只按调用方明确指定写入；缺项或类型不合规按字段修正，不删除条件。
- 出现输入参数问题时，逐个资源核对调用方明确绑定、其余参数命名规则和下游引用；环境/开关参数只供 `Conditions` 比较，不得 `Ref` 进策略属性充当内容，也不得误用角色、资源组查询等其他资源的输入。
- 输入参数仍不一致时按序排查：① 参数定义（名称、类型、不设 `Default`，`AllowedValues`/`NoEcho` 等元数据是否均为调用方明确要求）；② 属性绑定（每个必填属性接自己的专用参数，未误用另一资源的输入）；③ 下游引用（需要标识处用 `Fn::GetAtt` 的 `PolicyId`，不用输入参数替代返回值）。仍不能定位时按官方资源定义与[ROS 模板结构（Parameters）官方文档](https://help.aliyun.com/zh/ros/user-guide/overview-10)核对字段，不臆造缺失定义。

## 下游引用处置

被跳过策略的 `Ref`/`Fn::GetAtt` 引用项须逐项处置，否则栈失败：

1. **全模板引用清单**：查 `Fn::GetAtt` 第一元素为该策略逻辑 ID 的表达式与直接 `Ref` 该策略的位置，覆盖其他资源 Properties 与全部 Outputs（不能只看 Outputs）；逐项记录引用属性、位置与条件状态（同条件/无条件/不同条件）。
2. **逐项择一处置并记录理由**，不同引用项可不同：
   - **同条件跳过**：引用项只在创建策略的环境才有意义时，携带与资源同名且启用语义正确的 `Condition` 随资源一并跳过；被跳过项自身的下游引用继续追查，避免失败点后移。
   - **复用既有策略**：引用项在该环境也必须存在、且设计上本就复用栈外既有策略时，由调用方经专用输入参数传入已核实的既有 `PolicyId`，引用处改为 `{"Ref": "<参数名>"}`。`PolicyId` 是策略 ID，`ControlPolicyName` 只是策略名称，不是 ID；不得挪用本资源创建输入、角色 `RoleId`/`Arn` 或资源组 ID 充当策略标识；既有策略的实际存在与内容须由调用方或云端核实，模板可引用不证明存在。
   - **其他属性引用**（策略名称、内容、类型、生效范围、描述、被引用次数等）：同条件跳过，或改为调用方提供且已核实的来源；不留无条件 `Fn::GetAtt`，也不得用角色或资源组查询输出替代。
   - **随环境切换**：同一引用项需在新建策略输出与既有 ID 间切换时，条件函数写法先查[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)与官方定义，不臆造函数或取值。
   各处置均保留策略自身条件，不为消错删条件、强行创建或挪用另一资源的输入/输出。
3. **修正后重扫**：按第 1 步清单逐项确认处置已落地、无遗漏；实际创建与输出以栈事件和返回为准，不推断未证实的云端结果。

## 排查结论须记录的判断

排查结论须给出：① 条件链核对结果（环境取值、比较字面量、条件名、启用环境）；② 全模板引用清单（位置、引用属性、条件状态）；③ 每个引用的处置与理由；④ 配置核对项（必填属性、参数类型、`EffectScope` 取值与不可更新、逐项绑定、参数级约束与元数据字段是否均为调用方明确要求）。云端存在性、既有策略内容、策略绑定状态与实际部署结果未核实时标「未核实」并保留查询入口，不以模板字段齐备推定云端结果。

依据：[ALIYUN::ResourceManager::ControlPolicy 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-controlpolicy)属性表与返回值清单；条件核对与引用处置方法沿用[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)的已核实规则；条件语法见[ROS 条件（Conditions）官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
