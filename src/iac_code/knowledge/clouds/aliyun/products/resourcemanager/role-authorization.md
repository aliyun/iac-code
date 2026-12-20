# 核对角色授权就绪

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「关键约束」「查阅与复核」；条件分支的标识处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置：角色」，新建属性与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)；栈外存量角色纳管迁移中先核授权再切换引用的顺序见[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)。

## 何时采用

- 条件成立时栈新建 `ALIYUN::ResourceManager::Role`、不成立时复用调用方传入的既有角色标识，且下游要以该角色身份操作云上资源（含资源组内资源）：把标识交给下游前，两分支各自核对授权是否就绪，不能只核对标识可引用。
- 无条件新建或复用角色后判断「下游能否操作目标资源或资源组内资源」时同样适用；调用方以「角色标识可引用」「扮演策略已填」「资源组 ID 已传入」任一理由认定授权完成时，按本页核对。
- 本页只核对授权证据，存在性与权限的最终确认仍须云端验证。只核对条件语义、引用清单或属性写法时不必读本页，按入口索引读对应专题。

## 核对顺序与证据边界

先确认当前是新建还是复用分支、下游需要 `Arn` 还是 `RoleId`；有条件分支时按[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)核对条件与标识语义，再逐分支填写五项清单。角色官方定义只用于核对属性与返回，不用于推断操作权限；实例级授权仍须云端查询或调用方提供的可核对证据。授权来源缺口按下文「证据不足时的标记与查询入口」查资源组授权相关操作文档；网络不可用时按入口规则停止该渠道并标「未核实」，不为同一授权缺口反复抓取角色 schema。

## 不构成授权完成的三个信号

栈成功创建可确认角色已创建并写入扮演策略；复用分支的既有角色是否存在、能否被预期主体扮演仍须核实。两者都不证明扮演者对任何资源有操作权限：

- **角色标识可引用**：栈成功创建后的 `RoleId`/`Arn` 返回可标识新建角色；模板中的输出表达式或传入的既有标识本身不证明云端存在，也不携带操作权限信息。
- **`AssumeRolePolicyDocument` 已填**：扮演策略对应受信主体，回答「谁能扮演该角色」，不回答「扮演后能做什么」；官方属性表描述为「扮演角色的权限策略内容」，策略已填只说明文档存在，不证明下游所需的操作权限。角色定义仅 `RoleName`、`AssumeRolePolicyDocument`、`Description`、`MaxSessionDuration` 四属性，不含资源组字段，也不含操作权限策略字段。
- **资源组 ID 已传入或已查询**：产品概览说明资源组用于分组和授权管理（如为组设置管理员、独立管理组内资源），但授权管理是独立的产品能力，不随传入组 ID 或只读查询自动成立；`DATASOURCE::ResourceManager::ResourceGroup` 是只读查询、只返回元数据，不建立、不修改授权。只读边界见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。

依据：[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)、[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)、[DATASOURCE::ResourceManager::ResourceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-resourcemanager-resourcegroup)。

## 授权就绪逐项清单

授权就绪核对须对新建与复用两分支分别逐项列出以下五项并记录证据；任一项缺项或证据不足标「未核实」，不得以其余项已填推定整体就绪，不得默认已授权：

1. **受信主体**：谁将扮演该角色（下游服务、账号或主体）。新建分支核对 `AssumeRolePolicyDocument` 实际内容是否只允许预期主体扮演；复用分支向调用方确认并云端核实既有角色的扮演策略允许同一主体。策略字段已填不等于主体符合预期。
2. **下游所需操作**：下游将以该角色身份执行的具体操作（读取、写入、管理等），逐项列出，不用「可操作组内资源」「角色可用」笼统带过。
3. **目标资源或资源组范围**：操作落在哪些资源、哪个资源组。组 ID 只是范围标识，角色属性不含资源组字段，范围不会因传入组 ID 自动落到角色上；组范围须与调用方逐项确认并核实，不能由角色输出或组 ID 输入推定。
4. **授权来源**：上述操作与范围由哪条授权建立、授予对象与范围是否覆盖受信主体和目标资源、可核对的依据在哪。官方摘录未提供具体授权实现（附加权限策略等能力未确认），已知来源逐项记录依据；来源不明标「未核实」，查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中资源组授权相关操作文档，不臆造属性或机制。
5. **核实状态**：每项标「已核实（附依据）」或「未核实（写明查询入口）」，区分模板内可核对项与须云端核实项，不得以一句「已授权」代替逐项结论。官方资源定义只核实属性与返回语义，不证明具体角色的实例级授权；实例级结论须有云端查询或调用方提供的可核对证据。证据不足时整体标「未核实，需云端或调用方证据确认」，不得写成授权完成。

记录时可按分支逐项写：`分支｜受信主体｜下游所需操作｜目标资源或资源组范围｜授权来源｜核实状态`。每格附依据或标「未核实」；模板内可核对项与须云端核实项分开写。只有受信主体、操作、范围、授权来源均有可核对依据且覆盖一致时，才可写该分支授权就绪；任一项未核实，整体标「未核实，需云端或调用方证据确认」。角色必填属性齐备只支持模板编写，不支持「下游已授权」结论；不得为补齐授权结论向模板添加官方摘录未确认的授权属性或机制。

## 两分支不得仅凭标识视为权限等价

- **新建分支（条件成立）**：创建成功只证明角色存在、扮演策略已写入；受信主体是否符合预期按清单第 1 项核对，`RoleId`/`Arn` 可被 `Fn::GetAtt` 引用只证明标识可取；操作权限是否已配置按清单第 4 项另核授权来源，创建成功不等于授权完成。
- **复用分支（条件不成立）**：传入既有标识只说明模板可引用该输入，不证明云端存在；既有角色可能已带授权、也可能没有，其受信主体与既有授权是否覆盖下游所需操作与目标范围（尤其是否恰好覆盖目标资源组）须逐项向调用方或云端核实，不因新建分支「字段已配齐」推定复用角色同样就绪。
- **等价结论**：两分支的标识都能被下游引用，但标识可引用不等于权限等价；只有五项清单逐项一致且有依据时才可写「授权等价」，否则逐分支记录差异与未核实项，条件切换启用环境时逐分支重核。标识语义核对（`Arn` 与 `RoleId` 不可互替等）与条件处置见[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置：角色」。

## 证据不足时的标记与查询入口

官方角色摘录只列名称、描述、扮演策略、会话时长与返回属性，未提供具体授权实现。凡摘录未覆盖的机制，标注「未核实，需查询官方 schema/文档」，不把「未核实」当作「已授权」或「无需授权」，不在模板或本页推断补写。按缺口查：角色属性与返回查[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)；资源组授权相关操作查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中资源组文档；实际受信主体与授权关系以云端核实为准。
