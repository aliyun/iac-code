# 按环境启用证书资源

返回 [SSL 证书（CAS）产品入口](knowledge://clouds/aliyun/products/cas/cas.md)。

本页适用于按环境开关条件化创建证书资源、逐环境在复用既有证书/上传纳管（`ALIYUN::CAS::Certificate`）/新购（`ALIYUN::CAS::Order`）之间选路，或续期/私钥轮换时切换环境分支与输出；无条件的单资源上传见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。用环境开关决定是否创建证书资源（如仅某一环境上传证书、其余环境跳过）时，按以下方式组织条件、资源与输出。条件部署的通用结构见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 选型前置判定与查阅路径

单开关短路：调用方已固定 `Certificate`、只有一个开关控制资源与 `CertId` 输出、无沿用/新购分支时，跳过本节判定与下文多分支切换，直接读「开关参数与条件」及[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的输入、参数、输出三节。多环境或跨分支输出才按下列顺序判定。

逐环境选路按下列顺序判定，先排除不可行分支，再进入下文的开关与条件组织；不要先按「是否持有证书材料」选路、事后才发现输出不可行。单资源无条件上传不读本页，直达[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。标注「可直接作答」的判据已有官方来源；标注「需查官方 schema」的项以官方资源页或 `GetResourceType` 为准。

1. **先判下游是否需要创建期即可用的证书 ID**（可直接作答）：看下游资源引用或稳定输出是否要在本栈创建当时就取到证书 ID（如 `Fn::GetAtt` 取 `CertId`、`Fn::If` 切换 ID、下游资源绑定证书）。
   - 需要 → 该环境只选复用或上传分支：`Certificate` 创建即返回 `CertId`（官方 `Fn::GetAtt`，见[上传并纳管已有证书·输出与条件化引用](knowledge://clouds/aliyun/products/cas/certificate-upload.md)）；复用分支引用既有 `CertId`，栈外 ID 经调用方参数传入。
   - 新购分支在此被排除：官方资源页明确 `Order` 的 `Fn::GetAtt` 无可用输出属性，且下单成功不等于已签发或可部署（见[申请购买新证书·输出与易错边界](knowledge://clouds/aliyun/products/cas/certificate-order.md)），创建期拿不到可用证书 ID。不得把 `Order` 接入证书 ID 稳定输出切换，也不得为其臆造输出属性名或把 `Ref` 当作已核实的 ID 语义；`Fn::If` 的 ID 分支只能是「沿用既有 ID 参数」与「`Certificate` 新 `CertId`」。
   - 不需要创建期 ID（仅下单、签发后另行绑定）→ 才进入第 3 步的新购规格判定。
2. **材料持有、复用优先与账号内同名**（可直接作答）：按[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的「输入约束与敏感数据」与「变更与轮换的适用边界」既有顺序判定：既有证书可满足 → 沿用既有 `CertId`，不新建资源；已持有 PEM 证书内容与私钥且需新纳管 → 选 `Certificate`，新名称须账号内唯一；无可用既有证书或材料且需新签发 → 仅在第 1 步不要求创建期 ID 时进入第 3 步。输入与轮换细节不在本页重复展开。
3. **新购环境的下单规格**（部分需查官方 schema）：仅当下游不依赖创建期证书 ID、且确需向 CA 新签发时才选 `Order`。品牌与验证类型等已载枚举见[申请购买新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)；`DomainType` 与 `DomainCnt` 组合约束、`Service` 其余取值等标注以官方为准的项需查官方资源页或 `GetResourceType`。
4. **条件与输出的组织**（可直接作答）：分支确定后按下文「开关参数与条件」声明开关与条件，按「续期或私钥轮换时的条件分支与输出切换」组织分支与输出；沿用/上传分支的 `CertId` 输出、`Fn::If` 切换与逐分支回读按本页与上传专题执行，新购环境不声明证书 ID 输出切换。
5. **需查官方 schema 的项**（本库未确认，不推断）：`Certificate` 官方属性表之外的字段或约束、`Lang` 的可用取值、修改不可更新属性时 ROS 是替换还是报错、`Order` 的 `Ref` 主标识语义、`DomainType` 与 `DomainCnt` 的组合约束、`Service` 其余取值的语义、参数 `AssociationProperty` 的可用取值。查询入口为各自官方资源页或 ROS `GetResourceType`；摘录未覆盖的如实标注未确认。

## 开关参数与条件

1. 声明 String 开关参数，用 `AllowedValues` 枚举全部环境值，取值由调用方提供。
2. 在 `Conditions` 中为每个环境值用 `Fn::Equals` 定义条件：第一个操作数 `Ref` 开关参数，第二个为对应环境值，如 `{"Fn::Equals": [{"Ref": "<环境参数名>"}, "<环境值>"]}`。
3. 资源通过 `Condition` 字段挂载对应条件。
4. 只读取该条件资源的输出（`Fn::GetAtt` 或 `Ref`）挂载同一 `Condition`，避免条件为假时引用未创建的资源；跨沿用/新建分支返回不同 ID 的稳定输出见下文切换规则。

为每个环境值各声明一个条件时，跳过类环境可只声明条件、不挂载任何资源或输出；未被引用的条件不影响模板合法性。

单分支场景（只有一个 `Certificate` 分支、无沿用/新购切换）到此即可交付：输出取值与字段范围按[上传并纳管已有证书·输出与条件化引用](knowledge://clouds/aliyun/products/cas/certificate-upload.md)执行，不必再读下文的多分支切换规则。

## 续期或私钥轮换时的条件分支与输出切换

续期或私钥轮换不能按「改参数原地更新」设计；不可更新属性范围、沿用既有证书还是以新名称新建的判定顺序与新名称唯一性范围见[上传并纳管已有证书·变更与轮换的适用边界](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。落到条件部署上，按以下顺序切换：

1. **逐环境定分支**：先按「选型前置判定与查阅路径」确定每个环境走沿用、上传还是新购（需要创建期即可用证书 ID 的环境排除新购），再决定该环境是否声明新的 `Certificate` 资源；沿用分支不新建资源。
2. **新建分支挂条件**：新建的 `Certificate` 挂载该环境对应的 `Condition`，名称与证书材料按上传专题的变更要求提供。
3. **切换下游引用**：新建分支的下游引用改指新证书的 `CertId`（`Fn::GetAtt`）；沿用分支继续引用既有 `CertId`，既有 ID 来自栈外时经调用方参数传入，不引用本栈未创建的资源。下游资源若按环境条件化创建，挂载与所引用证书分支一致的条件，避免引用未创建证书。
4. **切换条件化输出**：先确定输出在哪些环境存在。只读取某环境新建资源的分支输出，挂载与该资源相同的 `Condition`；跳过类环境不创建输出，也不引用未创建资源。若同一输出名在沿用与新建环境都要返回 ID，输出存在条件须覆盖这两类环境（所有环境均返回时可不挂 `Condition`），不能只挂新建资源条件；在 `Value` 中用 `Fn::If` 选择沿用分支的既有 ID 参数与新建分支的新 `CertId`，不为同一输出名写多个冲突定义。逐分支确认被选中的取值只引用已创建资源或可用参数。证书 ID 输出切换只在沿用与上传分支间进行，`Order` 分支不得接入（见上文选型前置判定）。`Fn::If` 在 `Outputs` 属性值中受支持，`Condition` 为 true 才创建输出，语法见[官方 Fn::If 文档](https://help.aliyun.com/zh/ros/user-guide/function-if)与[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)。
5. **逐分支回读核对**：每个环境分支核对「资源是否创建 → 下游与输出引用目标 → 输出是否存在及其 `Condition`」一致，避免条件为假时引用未创建资源、沿用分支误挂新建条件导致输出缺失，或输出仍指向旧证书。
6. **不假定旧证书被自动替换或清理**：切换期新旧证书可能并存，引用须明确指向目标证书。

## 参数与输出的字段边界

参数命名与绑定复核、必填且无默认值的表达、私钥 `NoEcho`、`AssociationProperty` 取舍（环境开关参数同样适用）、输出是否附加 `Label` 等结论见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)的输入、参数与输出小节，本页不重复。下游引用创建资源实际返回的属性，创建与只读查询资源的返回属性分别按官方页核对。
