# 管理内网权威域名与 VPC 关联（ALIYUN::PVTZ::Zone）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

在 VPC 内自建内网权威域名、由 PrivateZone 应答解析记录时创建 Zone。若只是把命中某域名的请求交给外部 DNS 系统，改用[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；两者同域名、同生效范围并存时的应答优先级见该专题 `ZoneName` 说明。

## 依赖与关联顺序

- Zone 与 VPC 的关联是独立资源 `ALIYUN::PVTZ::ZoneVpcBinder`，关联后该 Zone 才在对应 VPC 内生效；同栈创建时，绑定资源用 `Ref` 引用 Zone 取 `ZoneId`（官方示例即此写法），由 ROS 推导创建顺序。换 Zone 会触及绑定资源不允许更新的 `ZoneId`，按替换对待。
- 绑定输入与“允许更新”边界（含项内 `VpcId`/`RegionId`）、10 个 VPC 上限、留空即解绑全部，以及按环境/条件在两套绑定集合间切换的更新路径判定，见[绑定与按条件切换 Zone 的 VPC 集合](knowledge://clouds/aliyun/products/pvtz/bind-zone-vpcs.md)（[ZoneVpcBinder 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zonevpcbinder)）。

## 配置与更新边界

以下取值与完整约束见 [Zone 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-zone)：

- `ZoneName`（String）必填、不允许更新：换域名只能新建 Zone 再迁移 VPC 关联与记录，不能原地改名。
- `ProxyPattern`（String，可选、允许更新，默认 `ZONE`）：`ZONE` 表示当前 Zone 不进行递归解析，`RECORD` 表示进行递归解析代理（子域名未配置解析记录时代理公网递归解析）。它决定未命中内网记录的查询是否走递归解析，行为敏感时按官方定义与实测确认。
- `ZoneType`（String，可选、不允许更新，默认 `AUTH_ZONE`）：另一取值 `CLOUD_PRODUCT_ZONE`（云产品 Zone），选型时先确认，创建后不能改。`ZoneTag` 可选、不允许更新，`ZoneType` 为 `AUTH_ZONE` 时被忽略。
- `Remark`、`ResourceGroupId`、`Tags` 可选、允许更新；`Tags` 为 `Key`/`Value` 对象列表，键值约束以资源定义为准。`IgnoredStackTagKeys` 可选、不允许更新，声明忽略资源栈引入的自定义标签。
- `Fn::GetAtt` 输出为 `ZoneId`、`ZoneName`、`ZoneType`、`ZoneTag`，不含 VPC 绑定信息；不得对未列出的属性编写 `Fn::GetAtt`。

## 存量 Zone 纳管与易错边界

- [官方导入支持列表](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)的 PrivateZone 节列出 `ALIYUN::PVTZ::Zone`（2026-12 核对，写导入模板前复查），存量 Zone 可经资源导入纳管，这一点与转发规则不同；导入流程、标识符属性获取与 `DeletionPolicy` 保留保护见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”，同一套 ROS 流程适用于所有可导入类型。导入 Zone 纳管的是域名本体，是否连带 VPC 绑定未在已核实来源给出，不能据此推断绑定已入栈；接管判定见[接管既有 Zone 的 VPC 绑定](knowledge://clouds/aliyun/products/pvtz/migrate-existing-zone-vpc-binding.md)。
- Zone 建好但未绑定 VPC 时，VPC 内查询不会命中该 Zone；排查“内网域名不生效”先核对绑定列表与地域；部分 VPC 失效或条件切换后的症状分流见[排查 Zone 的 VPC 绑定失效](knowledge://clouds/aliyun/products/pvtz/troubleshoot-zone-vpc-binding.md)。
