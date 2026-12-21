# 条件化新建 API 分组

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页处理用 `ALIYUN::ApiGateway::Group` 在 ROS 栈中条件化新建 API 分组时的交付核验：条件为假不提交新建，条件为真先定创建后不可更新的网络形态，再核对公网/私网子域名开关；不把栈成功、开关更新或 `SubDomain` 输出当作连通或生效证据。字段事实来自[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-group)，条件语义见[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 何时采用与分支核验

- **采用**：模板需要由栈创建 API 分组，后续 API、`ALIYUN::ApiGateway::StageConfig`、`ALIYUN::ApiGateway::SignatureBinding` 或 `ALIYUN::ApiGateway::TrafficControlBinding` 可用返回的 `GroupId` 引用该分组。只复用栈外分组时不要新建本资源；本页不臆造栈外分组查询或导入入口。
- **条件为假**：分组资源不参与本次提交；对应输出不生效，下游不得 `Ref`/`Fn::GetAtt` 本次被跳过的分组。若此时仍需分组 ID，须使用调用方明确给出的既有来源，并单独核实其存在。
- **条件为真**：分组资源、需要交付的输出与下游引用用同一为真条件；先定固定项，再提交。条件名、函数与操作数顺序沿用模板既有声明，不凭条件名判断，也不为“让引用可解析”而强行提交被跳过的资源。

## 创建前固定项

- `GroupName`：必填、可更新；名称唯一、4~50 个字符，须英文字母或汉字开头，仅可含英文字母、汉字、数字和下划线。该规则不套用 `ALIYUN::ApiGateway::Instance` 的 `InstanceName` 规则；同名提交在云端的冲突处置未证实，不推断。
- `InstanceId`：可选、不可更新，是分组实例类型，不是 `ALIYUN::ApiGateway::Instance` 的实例 ID，也不是 `DATASOURCE::ApiGateway::Instance` 的查询入参。仅在业务依赖网络形态时写入，取值仅 `api-shared-vpc-001`（专有网络）或 `api-shared-classic-001`（经典网络）；创建前定妥，不把后续更新当作切换配置。
- `PassthroughHeaders`：可选、不可更新，官方列出 `host` 透传。确需 host 透传时创建前写入；不扩展枚举，也不把该字段当作可后期调整的开关。
- `Description` 可更新且不超过 180 个字符；`BasePath`、`Tags` 可更新，`Tags` 最多 20 个。完整取值、路径示例与标签子字段约束以官方资源文档为准，本页不复制属性表。

## 子域名开关与输出核验

- `InternetEnable`、`VpcIntranetEnable` 均可选、可更新，分别表达是否启用公网/私网子域名。提交或更新开关只交付期望配置，不证明 DNS 解析、网络连通、安全策略或 API 已可访问；需访问结果时用官方查询与实际调用核验。
- 官方未说明两个开关省略时的默认值、开关与实例类型的联动、组合限制或互斥关系，也不说明生效时长；未证实时明确标注，不承诺云端结果。
- `Fn::GetAtt` 可输出 `GroupId`、`SubDomain`、`Tags`。`GroupId` 由系统生成且全局唯一；`SubDomain` 是系统绑定、用于测试 API 调用情况的二级域名。取得 `SubDomain` 不代表域名归属、解析、备案、自定义域名流程或访问已生效，也不要把它当生产访问证明。
- `AclId`、`InstanceType` 等是实例资源或 `DATASOURCE::ApiGateway::Instance` 的输出归属，不从分组资源代取；出现类型或输出错误时分别核对创建资源与只读查询的返回属性。

## 更新与交付检查

- 官方标记可更新的字段可随栈更新提交新值，但更新成功不证明云端生效；`InstanceId`、`PassthroughHeaders` 不可更新，改值后是报错、替换还是其他处置官方未说明，未核实前不规划为切换手段。
- 交付前逐项核对：目标条件在本次取值下为真；`GroupName` 满足命名规则；固定项已在创建前定妥；输出只用 `GroupId`、`SubDomain`、`Tags`；下游引用与输出条件一致；没有把实例资源、数据源或绑定资源的输入/输出误配到分组。
- 云端创建、域名解析、连通、发布与权限结果不经本页推断；未覆盖字段按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的顺序查官方资源定义，分组下游的环境变量边界见[更新分组环境变量](knowledge://clouds/aliyun/products/apigateway/update-stage-variables.md)。
