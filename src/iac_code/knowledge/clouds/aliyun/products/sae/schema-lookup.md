# SAE 资源字段核对与查询入口

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。

## 何时采用

编写或排查 SAE 命名空间、命名空间配置项（ConfigMap）、保密字典（Secret）、应用绑定 NLB（`ALIYUN::SAE::NlbBinding`）模板时，遇到本知识库未覆盖的字段、版本差异、官方摘录截断，或需要确认资源导入支持与标识符属性；文档检索或页面抓取失败、需要改用其他核对路径时同样适用。

## 核对入口

先复用已核实事实，再决定是否联网核对：本产品入口与专题中标注已对照官方定义核实的属性、必填性、更新行为、取值与输出列表可直接使用，引用页面记录的官方链接作为出处即可，不必为同一结论重新抓取页面。只有所需字段未被覆盖、摘录被截断或两处出处冲突时，才按下列顺序继续核对。

1. 先定位目标 ROS 类型与对应专题；摘录未覆盖的字段不外推到其他资源或部署模式。
2. 核对目标类型的官方资源定义：`ALIYUN::SAE::Namespace` 见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)，`DATASOURCE::SAE::Namespace` 见[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)，`DATASOURCE::SAE::Namespaces` 见[列表数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespaces)（批量输出与只读边界见[存量 SAE 命名空间批量盘点](knowledge://clouds/aliyun/products/sae/sae-namespace-bulk-inventory-and-migration.md)），`ALIYUN::SAE::ConfigMap` 见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)（创建选型、必填与命名约束见[SAE 命名空间配置项：选型与变更条件](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)，更新边界、迁移分流、存量迁入、导入核实与替换保护见[存量 SAE 配置项迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)），`ALIYUN::SAE::Secret` 见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)（用途与材料形态的选型判定见[SAE 保密字典：镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)，必填项与输出接线见[SAE 保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)，更新与替换见[SAE 保密字典凭据轮换与替换保护](knowledge://clouds/aliyun/products/sae/sae-secret-change-and-replacement.md)），`ALIYUN::SAE::NlbBinding` 见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-nlbbinding)（已核实的必填项、监听数量与取值、允许更新范围与输出见[SAE 应用绑定 NLB：配置约束与变更条件](knowledge://clouds/aliyun/products/sae/sae-nlb-binding-constraints.md)）。按 ROS 类型全名定位页面；其他产品的同名属性（如 KMS 凭据管理的 `SecretName`、`SecretData`）不是本类型的定义依据。
3. 仍需当前 schema 时，用 ROS `GetResourceType` 查询目标 `ResourceType`（[官方 API 说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。资源导入支持与标识符属性另行按 ROS 资源导入官方文档核实。
4. 证据仍不足时，把结论限定为「未确认」，并保留官方查询入口；不要根据字段名相似性推断必填性、允许更新性或输出属性，也不要用模型记忆补齐字段并写成已核实结论。

## 证据边界

- 摘录中的部分取值只能称为常见示例，不能写成完整枚举或校验白名单；以官方 schema 与完整资源定义为准。
- `Fn::GetAtt` 输出必须来自目标资源类型的输出列表；创建资源与数据源的输出不能混用。
- 资源页说明与 `GetResourceType` 属性摘要范围不一致时（例如可选取值或字符集），两处出处都保留，稳妥取值取交集，差异未核实前不写成确定结论；Secret 的类型取值差异见[SAE 保密字典：镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)，名称字符集差异见[SAE 保密字典常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)。
- 未确认的导入支持、字段约束或运行结果不得写成已支持、已校验或已部署成功。
- 名称解析、网络错误或元数据临时不可用都不代表字段、页面或资源类型不存在，不据抓取失败推断缺失，也不把临时失败写成接口或资源类型不受支持。检索工具报这类错误时，同一查询不反复重试：改用本页列出的官方资源定义链接与已核实专题继续核对，仍不足就把结论限定为「未确认」并保留官方查询入口，不用模型记忆补齐字段。
