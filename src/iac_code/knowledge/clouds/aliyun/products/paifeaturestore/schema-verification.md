# 核实 Datasource 字段与校验模板

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

本页处理离线已核实内容之外的问题：需要写入 `Config` 内部键值、所选引擎 `Uri` 地址格式、上游实例与工作空间的 ROS 资源类型；多个同类资源并存或调用方点名绑定需要逐项复核；需要云端校验，或工具不可用、临时故障时如何取舍。注册适用性按[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)的四道门槛判定；五项输入、参数命名与逐属性绑定、类型映射、返回属性、单属性输出与离线校验按[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)定稿，本页不重述。缺上游时先按主入口第 4 步查资源目录，不用本资源字段推断创建能力。流程可复用于其他 ROS 产品，替换目标资源类型即可。

## 查询顺序与工具区分

1. **先过适用性门槛，再查字段。** 缺上游或需创建上游时先查 ROS 资源目录与上游类型，不继续查本资源完整字段；五项齐备后才按需查未覆盖细节。必填项、枚举、长度、更新许可与返回属性无需重复查询或联网重取，只有 `Config` 内部键值、所选引擎 `Uri` 格式、上游资源的 ROS 类型才继续往下查，字段定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)为准。变更已有资源时另按[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)核对更新许可与资源归属。
2. 权威 schema 查询：仅在需要未覆盖细节时调用 ROS `GetResourceType`；查本资源时 `ResourceType` 传 `ALIYUN::PaiFeatureStore::Datasource`，查上游时传已确认的上游类型（会话提供 `aliyun_api` 时经其调用）。ROS 的模板、资源类型、模块是全局资源，任意地域查询结果相同，查一个地域即可，不要遍历地域列表。
3. 区分元数据工具：`aliyun_api_doc` 查 `GetResourceType` 时只返回该 API 自身的入参/响应契约，不接受 `ResourceType` 入参，不能替代上面的资源 schema 查询。
4. 官方文档细节（如 `Config` 键值、各类型 `Uri` 格式）：用 `aliyun_doc_search`（ROS 传 `category_id=28850`），摘要不够再获取完整官方文档。
5. 离线兜底：iac_code 自带的离线官方资源索引 `iac_code/tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json` 含本资源条目与官方文档 URL，元数据接口不可用时可作离线核实来源。定位文件时按该相对路径在工作副本或已安装的 `iac_code` 包目录下逐级 `ls`（源码布局常为 `<工作目录>/src/iac_code/...`），不要从文件系统根目录递归 `glob` 全盘搜索，那样容易触发命令超时而拿不到结果。读取时用 Python `json` 先判断顶层是列表还是字典再筛选，不要假定固定结构；只输出匹配 `ALIYUN::PaiFeatureStore::Datasource` 的条目，避免整份索引刷屏。

**定位边界：** 本产品全部专题已由[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)索引，按决策步骤直达即可，不跨产品 grep 搜索本产品资料；标准注册模板按接入专题定稿，通用参数页的默认元数据要求不构成预读理由。

## 工具可用性判断

- 以当前会话实际提供的工具列表为准；技能或文档提及的工具名（如 `aliyun_api`、`ros_validate_template`、`web_fetch`）不代表当前环境可用。工具未提供时不调用，改用已核实的离线知识，并在交付中说明未确认项与未执行的云端校验。
- 工具已提供但出现临时故障（如 DNS 解析失败、元数据暂时不可用）时，不据此认定该 API 不受支持；同一 URL 或接口失败一次后不重复抓取、改写同一地址或反复重试，直接改用已核实的离线结论与上文离线官方资源索引兜底，并如实说明未确认项与未执行的云端校验。

## 多资源与点名绑定的复核

模板包含多个同类资源、条件输出，或调用方点名了资源逻辑 ID 与参数绑定时，先记录这些明确指定项，再按[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)的「定稿」建立“属性 → 参数 → `Ref`”对照，逐资源核对：

- 每个资源用自己的逻辑 ID 前缀取参数，防止混用另一资源的 `InstanceId`、`WorkspaceId`、`Type`、`Uri`、`DatasourceName`、`Config`；参数已声明不等于绑定到了正确对象。
- 下游引用沿同一映射核对：`Fn::GetAtt` 第一个元素是该资源在 `Resources` 中的实际键，第二个元素在返回属性清单内；输出条件与被引用资源一致。
- 复用创建资源返回的 `Config` 时，先核对 `Map` 输入与 JSON 字符串返回的形态差异及所需转换，不要默认原样直传，见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 云端校验与未确认项

- 云端语法校验：ROS `ValidateTemplate`（`TemplateURL` 传工作目录内的本地模板路径），或环境提供的专用工具 `ros_validate_template`（入参 `template_url`）。二者均支持当前工作目录内的本地文件路径并自动读取内容，避免把大模板正文直接作为参数传递；核对资源类型、必填属性与枚举取值。
- 云端校验不可用时，按[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)的「离线校验与回读」执行，并如实说明完成的校验层级与未执行的云端校验。
- 经查官方文档与 schema 仍无法确认的字段，在交付中说明未确认，不臆造字段或云端结果。
